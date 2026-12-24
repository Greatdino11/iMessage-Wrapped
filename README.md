# Friendship, Wrapped

Your iMessage history as a colorful story: who you talk to most, who starts the conversations, and when each friendship was busiest. It runs entirely on your Mac.

**[Try the demo](https://greatdino11.github.io/iMessage-Wrapped/)**. It uses invented friends, so there's nothing to install.

[![Six story cards: Maya is the number one conversation, a guess that matched the data, awards for three friends, a chart of messages by month, Maya's texting habits, and a friend you may have forgotten.](docs/story.jpg)](https://greatdino11.github.io/iMessage-Wrapped/)

First you guess who you talk to most. Then the story shows how close you were, gives your friends awards like *The Conversation Starter* and *The Paragraph Writer*, and charts the last ten months with each of them.

## How it works

```mermaid
flowchart LR
    M["Messages database<br/>opened read-only"] --> A["Python on your Mac<br/>conversations, balance,<br/>habits"]
    C["Contacts<br/>names for numbers"] --> A
    A --> R["Report<br/>kept in memory"] --> P["Story in your browser<br/>React"]
```

- **It reads Apple's own database.** Messages keeps everything in a SQLite file. [`imessage.py`](backend/imessage.py) opens it read-only and checks which columns are there first, because Apple changes them between macOS versions.
- **A conversation ends after 8 quiet hours.** That one rule decides who starts conversations and how long they run.
- **Only one-to-one chats count.** A friend's posts in a group chat would look like messages to you, while yours wouldn't count as messages to them. Friends in busy groups would seem to do all the talking.
- **The Python side uses only the standard library**, so there's no other code to trust with your messages.

## Private by design

- Nothing is uploaded, and no AI reads your messages. Even the fonts are included, so the page never contacts another server.
- The app can't change your messages.
- The report disappears when you stop the app, and it only shows first names.
- The analysis service only answers your own Mac.

## The demo isn't a mock-up

[`demo.py`](backend/demo.py) invents seven friends and gives each one a personality: how often they start conversations, how fast they reply, how much they write. It writes about 29,000 messages from them into a copy of Apple's database layout, and the app analyzes those like real ones.

That also makes it a good test. The [tests](tests/test_report.py) check that the report finds the personalities that were put in.

## Run it on your Mac

You need [Node.js](https://nodejs.org/en/download) 22+ and [Python](https://www.python.org/downloads/macos/) 3.11+. New to Terminal? Follow the [step-by-step guide](docs/SETUP.md).

1. Give Terminal **Full Disk Access** in System Settings → Privacy & Security, then quit and reopen it. macOS needs this before any app can read Messages.
2. Start the analysis service:

   ```bash
   python3 backend/app.py
   ```

3. In a second Terminal window, start the page and open the address it prints:

   ```bash
   npx pnpm install && npx pnpm dev
   ```

To run the tests: `npx pnpm test`

## Limits

- Reactions such as a heart count as messages.
- Newer versions of macOS store some message text in a format the app doesn't read. Those messages still count, except toward The Paragraph Writer.
- Two friends with the same first name are combined.
- Friends need at least 400 messages with you to appear.
