import Base
import ./MODEL.bend as Model

law foreign_source_refused:
  for exact: Bool
  for branch: Bool
  for push: Bool
  for passed: Bool
  for workflow: Bool
  {Model.eligible(True{}, False{}, exact, branch, push, passed, workflow) == False{} : Bool}

law non_release_branch_refused:
  for push: Bool
  for passed: Bool
  for workflow: Bool
  {Model.eligible(True{}, True{}, True{}, False{}, push, passed, workflow) == False{} : Bool}

law exact_success_admitted:
  {Model.eligible(True{}, True{}, True{}, True{}, True{}, True{}, True{}) == True{} : Bool}

law entered_upload_not_recreated:
  for remote: Bool
  for publish: Bool
  for persisted: Bool
  {Model.may_create(True{}, remote, publish, persisted) == False{} : Bool}

law matching_remote_not_recreated:
  for publish: Bool
  for persisted: Bool
  {Model.may_create(False{}, True{}, publish, persisted) == False{} : Bool}

law no_durable_intent_no_creation:
  for publish: Bool
  {Model.may_create(False{}, False{}, publish, False{}) == False{} : Bool}

law read_only_never_creates:
  for persisted: Bool
  {Model.may_create(False{}, False{}, False{}, persisted) == False{} : Bool}

law disabled_provider_not_selected:
  for requested: Bool
  {Model.selected(False{}, requested) == False{} : Bool}

law incomplete_run_identity_refused:
  for origin: Bool
  for exact: Bool
  for branch: Bool
  for push: Bool
  for passed: Bool
  for workflow: Bool
  {Model.eligible(False{}, origin, exact, branch, push, passed, workflow) == False{} : Bool}
