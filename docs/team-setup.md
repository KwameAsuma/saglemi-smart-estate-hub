# Team setup check

Each member fills in their own row once their laptop is ready (issue #5). Add your row on a
branch and open a pull request: this is everyone's first contribution to the repository.

| Member | GitHub | Python | Git | Docker Desktop | Wireshark | `docker run hello-world` works | Date |
|---|---|---|---|---|---|---|---|
| Kwame Adom Asuma-Perprem | KwameAsuma | 3.14.0 | 2.52.0 | 29.10.1 | 4.6.10 | yes | 2026-12-04 |
| Wede Kelvin Sena | kwsena | 3.14.0 | 2.55.0 | 29.10.1 | 4.6.10 | yes | 2026-12-05 |
| Emmanuel Amuzu | EmmaTech18 | 3.14.0 | 2.56.1 | 29.10.1 | 5.0.0 | yes | 2026-12-06 |

## Finding your versions

Run each command in a terminal and copy the version number into your row.

```powershell
python --version
```
```powershell
git --version
```
```powershell
docker --version
```
```powershell
docker run hello-world
```

For Wireshark, open it and look at **Help -> About Wireshark**.

## Steps

1. Clone the repo and create a branch (see [CONTRIBUTING.md](CONTRIBUTING.md), sections 2-3):
   `git switch -c setup/<your-first-name>`
2. Fill in your row in this file. Change nothing else.
3. Commit: `git commit -am "Add <name> to the team setup check"`
4. Push the branch and open a pull request into `main` with `Refs #5` in the description.
5. Tick your name in issue #5. Kwame reviews and merges the pull request.
