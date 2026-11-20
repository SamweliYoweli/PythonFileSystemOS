# PythonFileSystemOS

This is a file system implementation for the CSC 456 Operating Systems course
at SDSU.

## Quick summary

The project provides a TCP client/server virtual file system. The server
creates one thread per client and applies a semaphore-only readers-writers lock
to each regular file. Multiple readers can access the same file concurrently,
but a writer gets exclusive access. Directory commands do not require a lock.

## Architecture

```text
                         TCP connection
    +----------------+  JSON messages  +----------------------+
    | client.py      | <--------------> | server_main.py       |
    | interactive or |                 | argument parsing      |
    | scripted client|                 +-----------+----------+
    +----------------+                             |
                                                   v
                                      +----------------------+
                                      | FileSystemServer     |
                                      | accept()             |
                                      | one thread/client    |
                                      +-----------+----------+
                                                  |
                                                  v
                                      +----------------------+
                                      | FileSystem            |
                                      | path validation       |
                                      | file operations       |
                                      +-----------+----------+
                                                  |
                                                  v
                                      +----------------------+
                                      | Lock table            |
                                      | normalized path ->   |
                                      | ReadersWritersLock    |
                                      +----------------------+
```

The lock table is protected by a semaphore. Each `ReadersWritersLock` uses a
resource semaphore and a reader-count semaphore; no mutex, monitor, condition
variable, or library readers-writers lock is used.

## Request and locking process

```text
Client sends command
        |
        v
Server validates request and resolves safe path
        |
        v
Is this a regular-file operation?
   no ---------> Execute directory/other command
   |
  yes
   |
   v
Find or create lock for normalized path
        |
        v
Log WAIT and acquire lock
   read/cp: shared reader lock
   write/mv/rm: exclusive writer lock
        |
        v
Apply optional delay, execute operation, send response
        |
        v
Release lock and log RELEASE
```

### Locking policy

| Command | Lock mode |
|---|---|
| `read` | Reader |
| `cp` when reading a file | Reader |
| `write` | Writer |
| `mv` when moving a file | Writer |
| `rm` when deleting a file | Writer |
| Directory commands | No lock |

Every command holds at most one file lock, so the design cannot deadlock.
Because this is the first readers-writers solution, a continuous stream of
readers can theoretically make a waiting writer starve.

## How to run

From the repository directory, start the server:

```powershell
python server_main.py --port 5000 --root storage --delay 10000
```

The `--root` option lets you choose the directory used as the server's
shared virtual filesystem root. For example:

```powershell
python server_main.py --port 5000 --root .\my_test_storage --delay 10000
```

If the selected directory does not exist, the server creates it.

Options:

- `--host`: interface to bind; defaults to `127.0.0.1`
- `--port`: TCP port; defaults to `5000`
- `--root`: shared virtual filesystem root
- `--delay`: milliseconds to sleep while `read` or `write` holds its lock

In another terminal, start an interactive client:

```powershell
python main.py --host 127.0.0.1 --port 5000
```

Or run commands from a script:

```powershell
python main.py --port 5000 --script .\commands.txt
```

## Quick concurrency experiment

1. Connect one client and prepare a file:

   ```text
   create shared.txt
   write shared.txt original-content
   quit
   ```

2. Create `read-test.txt` containing:

   ```text
   read shared.txt
   quit
   ```

3. Run this command in three terminals at nearly the same time:

   ```powershell
   python main.py --port 5000 --script .\read-test.txt
   ```

   With `--delay 10000`, the three reads should finish in about ten seconds,
   not thirty. The server log should show three `GET` events before the
   corresponding `RELEASE` events.

4. Run two scripts that write different contents to `shared.txt`
   simultaneously. Their `GET` events will be serialized, and a later read
   will see one complete version or the other, never a partial mixture.

Lock log entries include a timestamp, client ID, command, normalized path, and
the event (`WAIT`, `GET`, or `RELEASE`), which makes the experiments
observable.

## Included test scripts

The repository includes ready-to-run scripts:

### Comprehensive commands and error handling

Use `test_all_commands.txt` to test normal commands and expected errors:

```powershell
python main.py --port 5000 --script .\test_all_commands.txt
```

### Readers-writers setup

Use `readers_writers_setup.txt` once to create the shared and independent files
used by the readers-writers tests:

```powershell
python main.py --port 5000 --script .\readers_writers_setup.txt
```

### Three concurrent readers

Start the server with a 10-second delay so the lock events and overlap are easy
to observe:

```powershell
python server_main.py --port 5000 --root storage --delay 10000
```

Launch `readers_writers_read.txt` in three separate terminals:

```powershell
python main.py --port 5000 --script .\readers_writers_read.txt
```

All three reads should receive their locks concurrently and finish in roughly
10 seconds, rather than 30 seconds.

### Two concurrent writers

With the server still running with `--delay 10000`, launch
`readers_writers_writer_a.txt` and `readers_writers_writer_b.txt` in separate
terminals:

```powershell
python main.py --port 5000 --script .\readers_writers_writer_a.txt
```

```powershell
python main.py --port 5000 --script .\readers_writers_writer_b.txt
```

The second writer should remain at `WAIT` until the first writer reaches
`RELEASE`. The final file should contain the complete text from either writer
but never a mixture.

### The concurrent reader

We want to verify that a reader cannot access the file while a writer is modifying it.

Keep your server running with the 10000ms delay.

1. Start Writer A:

```powershell
python main.py --port 5000 --script .\readers_writers_writer_a.txt
```

2. Approximately 2 seconds later, start a reader in another PowerShell tab:

```powershell
python main.py --port 5000 --script .\readers_writers_read.txt
```

3. Start Writer B in a third tab:

```powershell
python main.py --port 5000 --script .\readers_writers_writer_b.txt
```

## Different files don't block each other

Now we're going to test whether two clients can write to separate files simultaneously.

We'll use:
- Client 1: `rw_shared.txt`
- Client 2: `rw_other.txt`

### Step 1

Keep your server running with:

```powershell
python server_main.py --port 5000 --root storage --delay 10000
```

### Step 2

Open two separate PowerShell tabs.

Client 1:

```powershell
python main.py --port 5000 --script .\readers_writers_writer_a.txt
```

Client 2:

```powershell
python main.py --port 5000 --script .\readers_writers_writer_b.txt
```

However, we need one small modification before running Client 2.

Open `readers_writers_writer_b.txt` and change:

```text
write rw_shared.txt content-written-by-client-b
```

to:

```text
write rw_other.txt content-written-by-client-b
```

## Writer waits for all readers

We're almost finished with the concurrency experiments!

Now we need to demonstrate that a writer cannot acquire its lock until every reader currently holding a lock has released it.

### Step 1

Start your server:

```powershell
python server_main.py --port 5000 --root storage --delay 10000
```

### Step 2

Start Reader 1 in PowerShell Tab 2:

```powershell
python main.py --port 5000 --script .\readers_writers_read.txt
```

### Step 3

Start Reader 2 in PowerShell Tab 3:

```powershell
python main.py --port 5000 --script .\readers_writers_read.txt
```

### Step 4

Start Reader 3 in PowerShell Tab 4:

```powershell
python main.py --port 5000 --script .\readers_writers_read.txt
```

Start these three readers approximately 1–2 seconds apart.

### Step 5

Start Writer A while the readers are still holding their locks in another PowerShell tab:

```powershell
python main.py --port 5000 --script .\readers_writers_writer_a.txt
```

### Operations on different files

Create an independent reader script or enter commands interactively while
`readers_writers_writer_a.txt` holds the shared file lock. Use
`rw_other.txt`, created by `readers_writers_setup.txt`, to verify that
operations on different files do not block each other.

```powershell
python main.py --port 5000
```

Then enter:

```text
read rw_other.txt
quit
```
