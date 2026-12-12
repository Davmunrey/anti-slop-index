## Writing or reviewing code

Apply this section when changing code. Keep the project's own build, style and review requirements.

### Before editing

- Trace a real input through its callers to the result or side effect. Identify the caller, which data they control, who owns it and which operation they may perform.
- Choose one intended outcome and one failure to test. Include a denied operation when access changes. Use synthetic fixtures with separate users or tenants. Keep credentials and production data out of examples, logs and test output.
- Reuse the project's validation, permission checks, safe rendering and storage APIs. Check a dependency's public interface and maintenance before adding it.

### While editing

- Validate shape, size and allowed values at the boundary. Enforce access on the server for the specific resource and operation. Deny by default when identity or ownership is uncertain.
- Keep data separate from executable instructions. Use parameterized queries, native text rendering and the project's approved encoding for the output context. Keep secrets in the designated secret store.
- Make failures observable without exposing sensitive data. Preserve consistent state on errors and retries. Keep checks enabled. Fix the cause of a warning before considering a documented exception.

### Before reporting success

- Run the project's relevant tests, type checks, linters and dependency checks in a trusted environment. Where installed, use slop-code verify on changed Python, JavaScript and TypeScript files. A clean static check says nothing about authorization across users or services.
- Test the expected outcome and failure through the public interface. For denied operations verify that no protected data was returned or changed. Repeat the checks after the fix.
- Report each problem with the file and location, observed behavior, impact, evidence, proposed correction and a regression test. Distinguish confirmed defects from review leads. List each check that did not run, its reason and the next step. Do not copy secrets into the report.

<!-- Anti-Slop Index by Davmunrey and contributors, CC BY 4.0. https://github.com/Davmunrey/anti-slop-index/blob/main/scorer/coding.md -->
