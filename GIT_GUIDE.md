# Git Guide

## Branches

The repository already has these three branches:

- abdelrahman
- yousef
- hamza

All three start from the Phase 4 baseline on main. The complete working project is on main so the app can run right away. Use your own branch for your FR fixes, review changes or Phase 5 work. Each branch keeps your own history.

Never delete a branch after merging. Do not click the Delete branch button on GitHub. Do not run git branch -d or git push origin --delete. Keeping the branch preserves the history and lets the team review your work later.

## Work Split

| Member | Requirements | Main files |
| --- | --- | --- |
| Abdelrahman | FR-01, FR-02, FR-03, FR-04, FR-05 | src/controllers/auth_controller.py, src/controllers/profile_controller.py, src/controllers/catalog_controller.py, src/models/user_model.py, src/models/course_model.py, src/views/base.html, src/views/register.html, src/views/login.html, src/views/profile.html, src/views/catalog.html |
| Yousef | FR-06, FR-07, FR-08, FR-12 | src/controllers/catalog_controller.py, src/controllers/plan_controller.py, src/models/course_model.py, src/models/section_model.py, src/models/plan_model.py, src/views/catalog.html, src/views/course_detail.html, src/views/plan.html |
| Hamza | FR-17, FR-18 | src/controllers/admin_controller.py, src/models/course_model.py, src/models/section_model.py, src/views/admin_courses.html, src/views/admin_course_form.html, src/views/admin_sections.html, src/views/admin_section_form.html |

Some files are shared because the features are connected. Read the notes below before you start.

- catalog_controller.py, course_model.py and catalog.html are shared by Abdelrahman for FR-05 and Yousef for FR-06 and FR-07. Keep both parts when you edit them.
- base.html is shared by Abdelrahman for login links and Hamza for admin links.
- section_model.py is shared by Yousef for course details and Hamza for admin sections.
- course_model.py is shared by all three members for catalog, search and admin course pages.

Pull the latest main before you start work on a shared file. If a merge conflict appears, keep the other member's code and add your changes on top.

## First Time Setup

Clone the repository:

```bash
git clone YOUR_REPOSITORY_URL
cd csai203-planner
git switch main
git pull origin main
```

The branches already exist on this computer. If you are on a new computer, create your branch one time:

```bash
git switch -c abdelrahman
git push -u origin abdelrahman
```

Use the same pattern for yousef and hamza.

## Abdelrahman

Requirements: FR-01 to FR-05.

Files:

- src/controllers/auth_controller.py
- src/controllers/profile_controller.py
- src/controllers/catalog_controller.py
- src/models/user_model.py
- src/models/course_model.py
- src/views/base.html
- src/views/register.html
- src/views/login.html
- src/views/profile.html
- src/views/catalog.html

Commands:

```bash
git switch main
git pull origin main
git switch abdelrahman
git add src/controllers/auth_controller.py src/controllers/profile_controller.py src/controllers/catalog_controller.py src/models/user_model.py src/models/course_model.py src/views/base.html src/views/register.html src/views/login.html src/views/profile.html src/views/catalog.html
git status
git commit -m "feat(auth): complete FR-01 to FR-05 accounts, roles, profile and catalog"
git push -u origin abdelrahman
gh pr create --base main --head abdelrahman --title "FR-01 to FR-05: accounts, roles, profile and catalog" --body "Registration, login, logout, role checks, student profile and course catalog."
```

## Yousef

Requirements: FR-06, FR-07, FR-08 and FR-12.

Files:

- src/controllers/catalog_controller.py
- src/controllers/plan_controller.py
- src/models/course_model.py
- src/models/section_model.py
- src/models/plan_model.py
- src/views/catalog.html
- src/views/course_detail.html
- src/views/plan.html

Commands:

```bash
git switch main
git pull origin main
git switch yousef
git add src/controllers/catalog_controller.py src/controllers/plan_controller.py src/models/course_model.py src/models/section_model.py src/models/plan_model.py src/views/catalog.html src/views/course_detail.html src/views/plan.html
git status
git commit -m "feat(planner): complete FR-06, FR-07, FR-08 and FR-12 search, details and semester plan"
git push -u origin yousef
gh pr create --base main --head yousef --title "FR-06, FR-07, FR-08 and FR-12: search, details and semester plan" --body "Course search and filter, course details, add and remove plan sections, and total credit hours."
```

## Hamza

Requirements: FR-17 and FR-18.

Files:

- src/controllers/admin_controller.py
- src/models/course_model.py
- src/models/section_model.py
- src/views/admin_courses.html
- src/views/admin_course_form.html
- src/views/admin_sections.html
- src/views/admin_section_form.html

Commands:

```bash
git switch main
git pull origin main
git switch hamza
git add src/controllers/admin_controller.py src/models/course_model.py src/models/section_model.py src/views/admin_courses.html src/views/admin_course_form.html src/views/admin_sections.html src/views/admin_section_form.html
git status
git commit -m "feat(admin): complete FR-17 and FR-18 course and section management"
git push -u origin hamza
gh pr create --base main --head hamza --title "FR-17 and FR-18: admin course and section management" --body "Create, edit, deactivate and reactivate courses. Create and edit sections with schedule validation."
```

## Open a Pull Request Without GitHub CLI

If gh is not installed, push your branch and open the repository page on GitHub. GitHub shows a Compare and pull request button for the branch. Choose main as the base branch and your branch as the compare branch. Add the title and description from the command above and create the pull request.

## Update Your Branch After a Merge

When another member merges work into main, bring it into your branch before you continue:

```bash
git switch main
git pull origin main
git switch abdelrahman
git merge main
```

Use your own branch name in place of abdelrahman.

## Rules

- Do not delete branches after merging.
- Do not commit the database file, .venv or __pycache__.
- Write a clear commit message with the FR numbers.
- Pull main before starting new work.
- Never force push to main.
