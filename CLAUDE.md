# Working in this repo

## Subagents
Six subagents live in `.claude/agents/`:
- **researcher**: looks up official docs and best practices before something is built.
- **reviewer**: checks changed code for bugs, security issues and messy code.
- **tester**: runs the project and reports what works and what is broken.
- **debugger**: finds the root cause of a problem and fixes it.
- **simplifier**: cleans up working code without changing what it does.
- **comparer**: compares two or more things and lays out the differences and trade-offs.

Use them on your own judgment, one or several at once, whenever the work is worth it. Never wait for Shamos to ask, because he will forget. Skip them for tiny changes.

## Small tweaks
For small changes (wording, styling, a one-line fix, a small adjustment):
1. Make the change.
2. Test it quickly yourself. Don't run the full workflow.

## Full workflow
A guide to the usual order. Use the steps that fit the work:
1. **Research:** use the researcher to check official docs and best practices.
2. **Build:** write the code.
3. **Review:** use the reviewer on the changes. Fix every Critical and High issue.
4. **Test:** use the tester to confirm everything works.
5. **Debug, if needed:** if anything is broken, use the debugger, then run the tester again.
6. **Simplify:** once everything passes, use the simplifier, then run the tester one more time.
7. **Commit.**

## Done means it passed
Before building, write down a short pass/fail list for the job: what it must do, plus these.
- It was opened and used, not just written.
- There are no errors in the browser console.
- Any facts or numbers shown were checked against a source.
- Nothing that worked before is broken.

Then loop: check the work against the list, fix what fails, check again. Use the tester or reviewer agent for the check, so the work isn't judged by the one who made it. Stop after three rounds. Show Shamos finished work that passed; if something still fails, say what and why. For small tweaks, a quick test is enough.
