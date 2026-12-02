# Repository instructions

Use Simplified Chinese when collaborating with the owner; keep public documentation primarily English.
This project contains a single Python standard-library CLI. Keep samples synthetic and never log payload values.
Before changing behavior, add an incremental regression test, then implement and run the complete cumulative suite.
Require an independent fresh-session diff review before every release. Fix project review findings autonomously,
re-run tests and request another independent review; user approval is not required for project review fixes or
releases. This exception is scoped only to this repository. External publication still needs authorization.
Do not infer a production incident from sample differences. Keep missing, explicit null, and no observation distinct.
Maintain CLI versions, README examples, release notes, and validation evidence together.
Saved-baseline comparisons validate each input before using its profile. Preserve
each source label, schema, shard IDs and truncation metadata on its own side;
missing legacy metadata stays unknown. Never profile baseline wrapper objects as samples.
