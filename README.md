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
python server_main.py --port 5000 --root storage --delay 2000
```

The `--root` option lets you choose the directory used as the server's
shared virtual filesystem root. For example:

```powershell
python server_main.py --port 5000 --root .\my_test_storage --delay 2000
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

   With `--delay 2000`, the three reads should finish in about two seconds,
   not six. The server log should show three `GET` events before the
   corresponding `RELEASE` events.

4. Run two scripts that write different contents to `shared.txt`
   simultaneously. Their `GET` events will be serialized, and a later read
   will see one complete version or the other, never a partial mixture.

Lock log entries include a timestamp, client ID, command, normalized path, and
the event (`WAIT`, `GET`, or `RELEASE`), which makes the experiments
observable.

## Included test scripts

The repository includes ready-to-run scripts:

- `test_all_commands.txt` exercises normal commands and expected errors.
- `readers_writers_setup.txt` creates the shared files used by the concurrency
  tests.
- `readers_writers_read.txt` is launched in three terminals to test overlapping
  readers.
- `readers_writers_writer_a.txt` and `readers_writers_writer_b.txt` are
  launched together to test exclusive writers.

Run the setup script once:

```powershell
python main.py --port 5000 --script .\readers_writers_setup.txt
```

Then launch three copies of the reader script, or launch both writer scripts,
from separate terminals:

```powershell
python main.py --port 5000 --script .\readers_writers_read.txt
python main.py --port 5000 --script .\readers_writers_writer_a.txt
python main.py --port 5000 --script .\readers_writers_writer_b.txt
```
