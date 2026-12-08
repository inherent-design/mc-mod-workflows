import Base
import ./MODEL.bend as Model
import ./LAWS.bend as Laws

def Laws.foreign_source_refused(exact, branch, push, passed, workflow):
  {==}

def Laws.non_release_branch_refused(push, passed, workflow):
  {==}

def Laws.exact_success_admitted():
  {==}

def Laws.entered_upload_not_recreated(remote, publish, persisted):
  {==}

def Laws.matching_remote_not_recreated(publish, persisted):
  {==}

def Laws.no_durable_intent_no_creation(publish):
  match publish:
    case False{}:
      {==}
    case True{}:
      {==}

def Laws.read_only_never_creates(persisted):
  {==}

def Laws.disabled_provider_not_selected(requested):
  {==}

def Laws.incomplete_run_identity_refused(origin, exact, branch, push, passed, workflow):
  {==}
