
# RepoPilot - Module Communication Contracts

Version: 1.0

These contracts define how the project modules exchange information.
All modules should use Python type hints and structured data.

## 1. GitHub Integration (Pranav)

Input:
- repository_url: string
- issue_number: integer

Output: IssueData

Fields:
- repository_url: string
- issue_number: integer
- title: string
- description: string
- labels: list[string]
- issue_url: string

Responsibilities:
- Fetch GitHub issues.
- Read issue metadata.
- Create working branches.
- Commit and push changes.
- Create pull requests.

## 2. Repository Intelligence (Rakshit)

Input:
- repository_path: string
- issue_title: string
- issue_description: string

Output: RepositoryContext

Fields:
- relevant_files: list[RelevantFile]
- summary: string

RelevantFile:
- path: string
- relevant_symbols: list[string]
- code_snippet: string
- relevance_reason: string

Responsibilities:
- Scan repository files.
- Detect programming languages.
- Index Python files.
- Extract classes and functions using AST.
- Find relevant code for an issue.
- Return ranked repository context.

## 3. Code Generation (Prajwal)

Input:
- issue_data: IssueData
- repository_context: RepositoryContext

Output: CodePatch

Fields:
- unified_diff: string
- explanation: string
- changed_files: list[string]

Responsibilities:
- Generate code changes.
- Validate unified diffs.
- Apply patches safely.

## 4. Testing (Prajwal)

Input:
- repository_path: string
- test_command: string

Output: TestResult

Fields:
- passed: boolean
- exit_code: integer
- stdout: string
- stderr: string

Responsibilities:
- Run tests inside an isolated environment.
- Capture execution logs.
- Diagnose test failures.
- Support bounded correction attempts.

## 5. Agent Orchestration (Atharv)

Responsibilities:
- Maintain shared workflow state.
- Coordinate module execution.
- Control workflow transitions.
- Handle failures and retries.
- Request human approval.
- Trigger pull request creation after approval.

## 6. Shared Development Rules

- Use Python type hints.
- Use Pydantic models for shared data structures.
- Keep module responsibilities separate.
- Use meaningful exceptions.
- Never hardcode credentials or API tokens.
- Never execute untrusted repository code on the host.
- Use isolated execution for tests.
- Never automatically merge pull requests.

## 7. Integration Principle

Each module should work independently first.

Once a module is functional, expose a clearly defined Python interface.
The orchestration layer will connect the modules using these contracts.
