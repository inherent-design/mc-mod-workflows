"""Compare-and-swap publication receipts, committed before entering a remote upload."""

import base64
import json
import re
from urllib.parse import quote

from .provider_http import HttpFailure, Refused


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


class Github:
    def __init__(self, http, repository, token):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
            raise Refused("Select one GitHub owner/repository")
        self.http, self.repository = http, repository
        self.headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token:
            self.headers["Authorization"] = "Bearer " + token

    def api(self, path, method="GET", value=None):
        url = f"https://api.github.com/repos/{self.repository}" + ("/" + path if path else "")
        return self.http.json(method, url,
                              self.headers, value)

    def source(self, path, revision):
        value = self.api(f"contents/{path}?ref={quote(revision, safe='')}")
        if value.get("encoding") != "base64" or value.get("type") != "file":
            raise Refused("GitHub source must be a complete ordinary file")
        return base64.b64decode(value["content"])


class GithubState:
    """A dedicated branch survives runner loss and artifact expiry. Never force-update it."""
    def __init__(self, github, branch="provider-publications"):
        if branch != "provider-publications":
            raise Refused("Use the dedicated provider-publications state branch")
        self.github, self.branch = github, branch
        self.initialized = False

    def initialize(self):
        try:
            self.github.api("git/ref/heads/" + self.branch)
        except HttpFailure as error:
            if error.status != 404:
                raise
            default = self.github.api("")["default_branch"]
            source = self.github.api("git/ref/heads/" + default)["object"]["sha"]
            try:
                self.github.api("git/refs", "POST", {"ref": "refs/heads/" + self.branch, "sha": source})
            except HttpFailure as race:
                if race.status != 422:
                    raise
                self.github.api("git/ref/heads/" + self.branch)
        self.initialized = True

    def path(self, key):
        if not re.fullmatch(r"[a-f0-9]{64}", key):
            raise Refused("Publication key must be a SHA-256 identity")
        return "publications/" + key + ".json"

    def read(self, key, *, ref=None):
        path = self.path(key)
        if ref is not None and not re.fullmatch(r"[a-f0-9]{40}", ref):
            raise Refused("Receipt read-back requires the acknowledged immutable commit")
        try:
            value = self.github.api(f"contents/{path}?ref={ref or self.branch}")
        except HttpFailure as error:
            if error.status == 404 and ref is None:
                # A missing branch/authentication must not masquerade as an empty ledger.
                self.github.api("git/ref/heads/" + self.branch)
                return None, None
            raise
        if value.get("encoding") != "base64":
            raise Refused("Publication state is incomplete")
        return json.loads(base64.b64decode(value["content"])), value["sha"]

    def write(self, key, value, expected):
        payload = {"message": "chore: record provider publication " + key[:12], "branch": self.branch,
                   "content": base64.b64encode(canonical(value) + b"\n").decode()}
        if expected is not None:
            payload["sha"] = expected
        try:
            acknowledgement = self.github.api("contents/" + self.path(key), "PUT", payload)
        except HttpFailure as error:
            if error.status in {409, 422}:
                raise Refused("Another attempt changed publication state; reconcile without uploading") from None
            raise
        if not isinstance(acknowledgement, dict):
            raise Refused("Publication receipt acknowledgement is incomplete; reconcile before uploading")
        commit_info = acknowledgement.get("commit")
        content = acknowledgement.get("content")
        if not isinstance(commit_info, dict) or not isinstance(content, dict):
            raise Refused("Publication receipt acknowledgement is incomplete; reconcile before uploading")
        commit = commit_info.get("sha")
        blob = content.get("sha")
        if (not isinstance(commit, str) or not re.fullmatch(r"[a-f0-9]{40}", commit)
                or not isinstance(blob, str) or not re.fullmatch(r"[a-f0-9]{40}", blob)
                or content.get("path") != self.path(key)):
            raise Refused("Publication receipt acknowledgement is incomplete; reconcile before uploading")
        # Read our acknowledged write, not a mutable branch view that can lag it.
        # The returned blob remains the expected revision for the next server-side CAS.
        observed, revision = self.read(key, ref=commit)
        if revision != blob or canonical(observed) != canonical(value):
            raise Refused("Publication receipt read-back differs; no further upload is permitted",
                          {"acknowledgedCommit": commit, "expectedBlob": blob, "observedBlob": revision})
        return revision
