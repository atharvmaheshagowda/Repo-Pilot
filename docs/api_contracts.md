
# RepoPilot - Module Contracts

All modules communicate through clearly defined inputs and outputs.

## 1. GitHub Integration - Pranav

Input:
- Repository URL
- GitHub issue number

Output:
- Repository URL
- Issue number
- Issue title
- Issue description
- Issue labels

## 2. Repository Intelligence - Rakshit

Input:
- Local repository path
- Issue title
- Issue description

Output:
- Relevant file paths
- Relevant code snippets
- Function and class names
- Relevance explanations

## 3. Code Generation - Prajwal

Input:
- Issue details
- Repository context
- Coding instructions

Output:
- Proposed unified diff
- Change explanation
- Changed file list

## 4. Testing - Prajwal

Input:
- Local repository path
- Applied code changes
- Test command

Output:
- Test status
- Exit code
- Standard output
- Standard error

## 5. Agent Orchestration - Atharv

Responsibilities:
- Manage shared workflow state
- Coordinate module execution
- Route between workflow steps
- Handle bounded retries
- Request human approval
- Coordinate pull request creation

## Important Rules

- Use Python type hints.
- Keep module responsibilities separate.
- Do not hardcode API keys or tokens.
- Return structured data rather than unstructured text wherever possible.
- Raise meaningful exceptions.
- Do not automatically merge pull requests.
