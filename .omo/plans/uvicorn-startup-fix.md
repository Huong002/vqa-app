# Fix WinError 10013 on uvicorn Startup

## TL;DR
Resolve Windows socket permission error when starting uvicorn by checking port conflicts, privileges, and firewall settings.

**Deliverables**:
- uvicorn starts successfully on localhost
- Root cause identified and documented

**Estimated Effort**: Quick

---

## Context
User receives `[WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions` when running `uvicorn main:app --reload`.

---

## Work Objectives
- Fix the socket error
- Get uvicorn running on an accessible port

---

## Verification Strategy
- **Infrastructure exists**: NO
- **Automated tests**: NO
- **Agent-Executed QA**: Each task includes manual verification steps

---

## Execution Strategy

### Wave 1 (Immediate - Sequential)
All tasks can run immediately in parallel or sequence – they are independent checks.

---

## TODOs

- [ ] 1. Check if target port is already in use

  **What to do**: 
  - Run `netstat -ano | findstr :8000` to see if port 8000 is in use
  - If in use, identify the PID and process

  **Recommended Agent Profile**: quick

  **Parallelization**: Can Run In Parallel: YES

  **Evidence**: `.omo/evidence/task-1-port-check.txt`

  **QA Scenarios**:
  ```
  Scenario: Port check command executes
    Tool: Bash
    Preconditions: Terminal available
    Steps:
      1. Run: netstat -ano | findstr :8000
      2. Verify command output (either PID listed or "no entries")
    Expected Result: Command completes with exit code 0
    Evidence: .omo/evidence/task-1-port-check.txt
  ```

- [ ] 2. Run uvicorn with elevated (Administrator) privileges

  **What to do**:
  - Close current terminal
  - Reopen PowerShell/CMD as Administrator
  - Run `uvicorn main:app --reload --port 8000`

  **Recommended Agent Profile**: quick

  **Parallelization**: Can Run In Parallel: YES | Blocked By: None

  **Evidence**: `.omo/evidence/task-2-admin-run.txt`

  **QA Scenarios**:
  ```
  Scenario: uvicorn starts with admin privileges
    Tool: Bash (interactive via tmux)
    Preconditions: Directory navigated to project root
    Steps:
      1. Run: uvicorn main:app --reload --port 8000
      2. Wait 5 seconds for startup
      3. Check if "Application startup complete" appears in output
    Expected Result: uvicorn starts without WinError 10013
    Failure Indicators: WinError 10013 in output
    Evidence: .omo/evidence/task-2-admin-run.txt
  ```

- [ ] 3. Try non-privileged port (8080)

  **What to do**:
  - Run `uvicorn main:app --reload --port 8080`

  **Recommended Agent Profile**: quick

  **Parallelization**: Can Run In Parallel: YES

  **Evidence**: `.omo/evidence/task-3-alt-port.txt`

  **QA Scenarios**:
  ```
  Scenario: uvicorn starts on port 8080
    Tool: Bash
    Preconditions: Terminal available
    Steps:
      1. Run: uvicorn main:app --reload --port 8080
      2. Wait 5 seconds
      3. Look for startup confirmation
    Expected Result: No WinError on startup, app accessible at http://localhost:8080
    Evidence: .omo/evidence/task-3-alt-port.txt
  ```

- [ ] 4. Check Windows Firewall for blocked port

  **What to do**:
  - Open Windows Defender Firewall → Advanced Settings
  - Check if inbound rule exists for port 8000/8080
  - If blocked, create allow rule or disable Firewall temporarily for testing

  **Recommended Agent Profile**: quick

  **Parallelization**: Can Run In Parallel: YES

  **Evidence**: `.omo/evidence/task-4-firewall-check.txt`

  **QA Scenarios**:
  ```
  Scenario: Firewall rule verification
    Tool: Bash (to log current state)
    Preconditions: Windows system
    Steps:
      1. Run: netsh advfirewall firewall show rule name=all | findstr "8000\|8080"
      2. Record output
    Expected Result: Either rules found or "No rules match" indicating no explicit block
    Evidence: .omo/evidence/task-4-firewall-check.txt
  ```

- [ ] 5. Identify conflicting processes

  **What to do**:
  - Run `Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess` in PowerShell
  - Kill any unnecessary processes blocking the port

  **Recommended Agent Profile**: quick

  **Parallelization**: Can Run In Parallel: YES

  **Evidence**: `.omo/evidence/task-5-process-check.txt`

  **QA Scenarios**:
  ```
  Scenario: Conflicting process check
    Tool: Bash (PowerShell)
    Preconditions: PowerShell available
    Steps:
      1. Run PowerShell command to check port 8000 ownership
      2. If PID exists, note process name
    Expected Result: Either no process or identified conflicting process
    Evidence: .omo/evidence/task-5-process-check.txt
  ```

---

## Final Verification Wave

- [ ] F1. Verify uvicorn is running

  **Recommended Agent Profile**: oracle

  **QA**: Confirm at least one port works and app is accessible.

---

## Commit Strategy
- N/A - Configuration/debugging fix only

---

## Success Criteria
- uvicorn starts without error on localhost:8000 or localhost:8080
- Browser can reach http://localhost:8000 or http://localhost:8080