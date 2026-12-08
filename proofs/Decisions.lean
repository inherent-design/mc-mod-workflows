import Std

namespace ModWorkflows

-- Independent mathematical decisions. No claim about the filesystem or API.
def eligible (identity origin exact branch push passed workflow : Bool) : Bool :=
  identity && origin && exact && branch && push && passed && workflow

theorem foreign_source_refused (identity exact branch push passed workflow : Bool) :
    eligible identity false exact branch push passed workflow = false := by simp [eligible]

theorem non_release_branch_refused (identity origin exact push passed workflow : Bool) :
    eligible identity origin exact false push passed workflow = false := by simp [eligible]

theorem non_push_refused (identity origin exact branch passed workflow : Bool) :
    eligible identity origin exact branch false passed workflow = false := by simp [eligible]

def mayCreate (entered remote publish persisted : Bool) : Bool :=
  !entered && !remote && publish && persisted

theorem entered_not_recreated (remote publish persisted : Bool) :
    mayCreate true remote publish persisted = false := by simp [mayCreate]

theorem durable_intent_required (entered remote publish : Bool) :
    mayCreate entered remote publish false = false := by simp [mayCreate]

theorem read_only_no_creation (entered remote persisted : Bool) :
    mayCreate entered remote false persisted = false := by simp [mayCreate]

def selected (enabled requested : Bool) : Bool := enabled && requested

theorem disabled_not_selected (requested : Bool) : selected false requested = false := by simp [selected]

end ModWorkflows
