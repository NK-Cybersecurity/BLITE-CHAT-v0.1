# BLITE CHAT (Blake Light Chat)

*Prototype, for friends. [Version française](LISEZ-MOI-TABARNAK)*

A private, IRC-style chat for friends, using the Veilid network. Supports one room at a time; no member lists or user accounts.
The app is in French by default; run `py blite.py lang=en` for English (the choice is remembered). Commands, the 30 words, and the 8 check words are never translated.

> **Prototype, never audited. Do not use it for anything where your security is at stake.**

## Installation for Windows 10 and 11

### 1. Dependencies

In an elevated PowerShell window (administrator mode, lulz), copy and paste this line:

```powershell
winget install -e --id Python.Python.3.12 --source winget --accept-package-agreements --accept-source-agreements; wsl --install -d Ubuntu
```

The dependencies should begin installing... please wait a moment. There shouldn't be any red text!

**NEXT, YOU MUST RESTART YOUR COMPUTER!!!**

### 2. The Veilid node

Open "Ubuntu" from the Start menu, choose a Linux username and password, then copy this line
(this is the official Veilid installer; just press Enter when prompted):

```sh
curl -fsSL https://install.veilid.com/install.sh | sh
```

Keep the Ubuntu window open while you chat: if you close it, Windows might shut down the node.

### 3. BLITE

Use a standard PowerShell window (NOT as an administrator), in the folder where you saved `blite.py`:

```powershell
py -3.12 blite.py
```

Upon the first launch, it will ask for permission to install its required libraries. Say yes; this takes about a minute.

### WIN2VEILID (optional): running without Ubuntu, via a tunnel

Tested on 25 December 2026 against a server node: the tunnel reached the node's local JSON API (Veilid 0.6.0) and it answered. A full chat between two different computers through a tunnel is still untested. Only applicable if the person inviting you has a node on a server and has provided you with SSH access. Whoever holds the tunnel controls that node: server owners should give each friend a no-shell account with their own SSH key, never root.
Replace `ACCOUNT` and `SERVER`, then leave this window open while you chat:

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5959:127.0.0.1:5959 ACCOUNT@SERVER
```

If it says that port 5959 is already in use, you already have a node running here: no need for the tunnel.
Your messages are encrypted before entering the tunnel, but the server can see when you connect and from where.

## Installation for Linux and Mac

1. [Python 3.12.5 or higher](https://www.python.org/downloads/) (Linux: `sudo apt install python3-tk python3-venv`).
2. A Veilid node running on the same computer, see below.
3. Run `python3 blite.py`. Upon the first launch, it will ask for permission to install its required libraries into its own local folder.

To share it with a friend: just send them `blite.py`, that's all you need!!!!

## The node

- Linux: [official guide](https://gitlab.com/veilid/veilid/-/blob/main/INSTALL.md)
- Mac: `brew install veilid` (not maintained by the Veilid team)
- Windows: no package provided in the official guide; it runs within WSL using the Linux method, see above.

BLITE only communicates via `127.0.0.1:5959`. **Never open this port to the Internet or on your router: it grants control over the node.**

## In the chat room

Press Enter to send; use Shift+Enter to start a new line. "Copier le dernier message" (copy last message) and the right-click option copy
only the text: no name, no timestamp, and no trailing newline.

| Command | What it does |
|---|---|
| `/nom X` | Change your name to X |
| `/nom` | Pick a random name |
| `/controle` | Show 8 words to compare out loud with the other person |
| `/inviter` | Show the invitation |
| `/quitter` | Leave the room and remove your messages from it |
| `/aide` | Help |

Operator commands, in rooms with roles (root and quantops). Orders are signed; a quantop can do nothing against root or another quantop, and there are ten quantops at most.

| Command | Who | What it does |
|---|---|---|
| `/silence NAME SECONDS` | quantops, root | Mute someone for a time (300 seconds if no number is given) |
| `/quantop NAME` | root | Appoint a quantop |
| `/dequantop NAME` | root | Remove a quantop |

Planned, not implemented yet: `/summon` (call an operator, once a day, both sides must accept), `/postuler` (apply to become a quantop), `/kick` and `/ban` (remove or block for a time), `/coup` (vote to replace a quantop), `/sacrifice` (ask for computing power for the cause, everyone answers for their own computer), `/terminate` (block forever) and `/beacon` (open the room for 5 minutes).

| Room | Capacity | Per message |
|---|---|---|
| One-on-one | 2 | ~23,000 characters |
| Friends | 32 | ~31,000 characters |
| Large | 1000 | ~650 characters |

## Key and words

The Blake key and the 30 words are derived from the same secret. The key is encrypted using your password and then secured: via a TPM chip
on Windows and Linux, or the Keychain on Mac. If no chip is present, BLITE will notify you and proceed using only your password.

Broken computer or forgotten password: "Récupérer avec mes 30 mots" (recover using my 30 words). Without the words or the computer, the
account is lost.

Keep your key and your 30 words on paper, offline. No one should ever ask you for them.

## Limitations, let's be honest

- **The invitation is the key to the chatroom.** Anyone who has it can enter, read everything, and even delete other people's messages.
  In a one-on-one conversation, an invitation can only be used once; use `/controle` to verify that you are talking to the right person.
- No forward secrecy: anyone who obtains your Blake key and the invitation can read the existing content of the chatroom.
- Messages remain on the Veilid network for a period of time, in encrypted form. Each user stores their own 20 most recent messages.
  `/quitter` removes your messages from the room, but not from the screens of others.
- BLAKE3 is used for keys, codes, and verification. It is not an encryption algorithm: messages are encrypted using ChaCha20-Poly1305,
  and signatures are handled via Ed25519.
- The key is not stored "inside" the chip; rather, the chip holds the secret used to unlock it. Malicious software running in your session
  can see everything.
- Email addresses are verified only if you provide an email account to send from. This verification is performed locally by your computer
  and does not serve as proof to others.
- 1,000 people is the limit of the format. It has only really been tried with two. Sending a message takes between 1 and 6 seconds,
  sometimes up to 20 seconds in a large room.

## Tested, not tested

- ✅ A real TPM chip on Windows 11; installation; two copies through the same Veilid node; an SSH tunnel to a server node's local API (WIN2VEILID, server side).
- ❌ Two different computers chatting; Linux; Mac; sending a real email.
