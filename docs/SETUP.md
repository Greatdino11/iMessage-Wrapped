# Setting up Friendship, Wrapped

This guide is written for someone who does **not** normally use developer tools.

## Before you start

You need:

- A Mac with the Messages app and your iMessage history on it.
- This project folder somewhere easy to find, such as your `Downloads` folder or Desktop. On the [project page](https://github.com/Greatdino11/iMessage-Wrapped), choose **Code → Download ZIP**, then open the ZIP.
- An internet connection for the one-time setup.
- Node.js 22 or newer and Python 3.11 or newer.

If you have not installed those two tools, download and install the **LTS** version of [Node.js](https://nodejs.org/en/download) and the current macOS installer from [Python.org](https://www.python.org/downloads/macos/). After each installation, close and reopen Terminal.

## Step 1: Find the project folder

1. Open Finder and find the folder containing this project.
2. Right-click the folder while holding **Option**.
3. Choose **Copy “…” as Pathname**.

For example, the path might look like this:

```text
/Users/your-name/Downloads/iMessage-Wrapped-main
```

Keep that copied for the next step.

## Step 2: Open Terminal

1. Press **Command + Space**.
2. Type `Terminal`.
3. Press **Return**.

Paste the following into Terminal, replacing the example path with the project path you copied:

```bash
cd /Users/your-name/Downloads/iMessage-Wrapped-main
```

Press **Return**. Terminal should now be “inside” the Friendship, Wrapped folder.

## Step 3: Install the app once

In that same Terminal window, paste this command and press **Return**:

```bash
npx pnpm install
```

The first run can take a minute or two. If it asks to install `pnpm`, type `y` and press **Return**. You only need to do this again if the project’s dependencies change.

## Step 4: Give Messages access permission

macOS protects iMessage history, so it needs one permission before the app can read it.

1. Open **Apple menu → System Settings**.
2. Go to **Privacy & Security → Full Disk Access**.
3. Click the **+** button.
4. Add and enable **Terminal**. If you use iTerm or Codex to run the commands, enable that app instead.
5. Fully quit Terminal with **Command + Q**, then open Terminal again.

Important: this permission belongs to the app that runs the commands, not to your web browser.

## Step 5: Start Friendship, Wrapped

You need two Terminal windows open at the same time.

### Terminal window 1: start the private analysis service

Open Terminal, go back to the project folder using the `cd` command from Step 2, then run:

```bash
python3 backend/app.py
```

Leave this window open. It should say something similar to:

```text
Friendship, Wrapped API → http://127.0.0.1:8000
```

### Terminal window 2: start the website

Open a second Terminal window. Go to the same project folder again, then run:

```bash
npx pnpm dev
```

Terminal will print a local address similar to:

```text
http://localhost:5173/
```

Click that address, or copy and paste it into Safari or Chrome.

## Step 6: Use the app

1. Click **Discover your story**.
2. Confirm that Messages is ready.
3. Click **Generate my report**.
4. Optionally make your prediction for who you message most.
5. Let the analysis finish, then move through the Friendship Wrapped story cards.

The report only includes saved contacts with at least 400 messages, counted from one-to-one chats. Group chats and FaceTime records are left out. It shows first names only, and combines entries with the same first name.

To leave someone out, start the analysis service with their first name:

```bash
python3 backend/app.py --exclude Alex
```

If macOS asks whether Friendship, Wrapped may access Contacts, choose **Allow**. This lets the app replace phone numbers and email addresses with saved contact names.

## What stays private

- The original iMessage database is opened **read-only** and is never changed.
- Messages, contacts, and analysis stay on your Mac.
- Nothing is uploaded to a server.
- No AI service reads or interprets your messages.
- The report is held in memory while the app runs. You can clear the current report from the Privacy page.

## When you are finished

Go to each Terminal window and press:

```text
Control + C
```

This stops the local app. Nothing is running in the background afterward.

## Common problems

### “Unable to open database file” or “Full Disk Access needed”

Terminal does not yet have permission to read Messages.

1. Repeat Step 4 and make sure **Terminal** is enabled under Full Disk Access.
2. Quit Terminal completely with **Command + Q**.
3. Reopen both Terminal windows and start the app again.

### I see phone numbers or email addresses instead of names

Make sure the person is saved in the Mac Contacts app with the same phone number or email they use in Messages. Also allow Contacts access if macOS asks. Then restart the Python service and create a fresh report.

### The browser says it cannot connect

Make sure both Terminal windows are still open:

- One running `python3 backend/app.py`
- One running `npx pnpm dev`

Then open the exact `http://localhost:…` address printed by the second window.

### Terminal says `npx: command not found` or `node: command not found`

Install the LTS version of Node.js from [nodejs.org](https://nodejs.org/en/download), then quit and reopen Terminal before trying again.

### Terminal says `python3: command not found` or the version is too old

Install Python from [python.org](https://www.python.org/downloads/macos/), then quit and reopen Terminal.

### A port is already in use

This usually means Friendship, Wrapped is already running in another Terminal window. Find that older window and press **Control + C**, then start the command again.
