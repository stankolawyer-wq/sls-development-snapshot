# SLS AI Core — Full Audit and Final Design

## Existing SLS baseline

SLS already has stable business modules and a frozen Document Platform. AI
must not call providers directly from Documents, Cases, Tasks or Finance.

## Architectural risks identified

1. Direct provider calls from feature modules would create duplicated security,
   logging and error handling.
2. Prompt text scattered across views/services would become unversioned.
3. Sending whole database objects would leak excessive personal data.
4. Automatic write actions without confirmation would be unsafe.
5. Provider credentials stored in database or code would be unacceptable.
6. AI output without structured schemas would be difficult to validate.
7. No audit model would make errors and costs impossible to trace.
8. Building Document Intelligence first would hard-code AI into one module.

## Final architecture

All AI operations go through:

Feature -> AI Gateway -> Instruction Registry -> Context Engine ->
Provider Adapter -> Structured Result -> Approval Layer -> Audit Log.

### Foundation contracts

- provider adapter interface;
- mock provider;
- central gateway;
- context adapters;
- instruction registry;
- tool registry;
- approval workflow;
- request/action/session/message models;
- permission layer;
- health and acceptance checks;
- AI Workspace.

### Package 2 contract — Document Intelligence

Must plug into the same Gateway, Context, Instruction, Tool and Audit contracts.
It will add plain DOCX analysis, automatic marker injection, mapping, Smart
Form, draft scenario and document review.

### Package 3 contract — Legal Intelligence + Knowledge + Actions

Must add case/evidence intelligence, knowledge retrieval with citations and
confirmed actions for Tasks/Calendar/Finance, without replacing Foundation
contracts.

## Security defaults

- default provider: mock;
- external transfer: denied;
- real secrets: environment/secret manager only;
- AI writes: proposal -> approval -> execution;
- personal-data flag stored in request log;
- full request history visible to administrators;
- no autonomous legal filing, sending or financial action.

## Release state after Package 1

Foundation is operational but does not claim legal intelligence. It provides a
complete tested platform on which Packages 2 and 3 can be integrated without
new parallel architecture.
