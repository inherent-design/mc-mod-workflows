import Base

# Explicit decisions only. Runtime adapters supply the checked facts.
def eligible(identity: Bool, origin: Bool, exact: Bool, branch: Bool, push: Bool, passed: Bool, workflow: Bool) -> Bool:
  Bool.and(identity, Bool.and(origin, Bool.and(exact, Bool.and(branch, Bool.and(push, Bool.and(passed, workflow))))))

def may_create(entered: Bool, remote: Bool, publish: Bool, persisted: Bool) -> Bool:
  Bool.and(Bool.not(entered), Bool.and(Bool.not(remote), Bool.and(publish, persisted)))

def selected(enabled: Bool, requested: Bool) -> Bool:
  Bool.and(enabled, requested)
