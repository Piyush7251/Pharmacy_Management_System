# Pharmacy Management System — Workspace Automation Rules

## 1. Frontend & Website Parity
- Whenever any change is made to the UI or browser RPC logic, keep these files synchronized cleanly:
  - [ui/desktop/index.html](ui/desktop/index.html), [ui/web/index.html](ui/web/index.html), and [website/index.html](website/index.html)
  - [ui/desktop/local_backend.js](ui/desktop/local_backend.js), [ui/web/local_backend.js](ui/web/local_backend.js), and [website/local_backend.js](website/local_backend.js)

## 2. Verification Before Commit
- After adding a new feature or modifying application code, run the test suite and verify all tests pass before committing:
  ```powershell
  .\.venv\Scripts\python.exe -m unittest tests.test_all_features -v
  ```

## 3. Automatic Git Commit & Push on Completed Features
- Whenever a new feature, enhancement, or bug fix is completed and verified, **automatically commit and push it to GitHub** without waiting for a separate commit request:
  1. Inspect changed files with `"C:\Program Files\Git\cmd\git.exe" status -u` and confirm no temporary/log/database files are included.
  2. Stage the intended project files (`"C:\Program Files\Git\cmd\git.exe" add -A`).
  3. Create a clear Conventional Commit (`feat: ...`, `fix: ...`, `chore: ...`) summarizing the new feature or fix.
  4. Push automatically to GitHub using cached credentials:
     ```powershell
     $env:GIT_TERMINAL_PROMPT = "0"
     & "C:\Program Files\Git\cmd\git.exe" -c credential.interactive=never push origin main
     ```
  5. Verify clean status (`"C:\Program Files\Git\cmd\git.exe" status`) and report the commit hash in the final response.
  - Skip auto-committing only for pure read-only Q&A turns or when the user explicitly asks not to commit/push.
