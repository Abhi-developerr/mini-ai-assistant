import { useEffect, useRef, useState } from "react";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import {
  Compass,
  Plus,
  Send,
  FileUp,
  MessageSquare
} from "lucide-react";

import {
  createThread,
  getThreads,
  getMessages,
  uploadDocument,
  rebuildIndex,
  streamRequest
} from "./api";

import "./App.css";


function App() {

  const [threads, setThreads] = useState([]);

  const [threadId, setThreadId] = useState(null);

  const [messages, setMessages] = useState([]);

  const [draft, setDraft] = useState("");

  const [busy, setBusy] = useState(false);

  const [progress, setProgress] = useState("");

  const [approval, setApproval] = useState(null);

  const [error, setError] = useState("");

  const [documentStatus, setDocumentStatus] =
    useState("");

  const busyRef = useRef(false);

  const bottomRef = useRef(null);

  const approvalCalls = Array.isArray(approval?.request?.tool_calls)
    ? approval.request.tool_calls
    : [];

    useEffect(() => {

    let active = true;

    getThreads()

      .then(data => {

        if (active) {

          setThreads(data.threads);
        }
      })

      .catch(() => {

        if (active) {

          setError("Unable to connect to backend.");
        }
      });

    return () => {
      active = false;
    };

  }, []);


  useEffect(() => {

    bottomRef.current?.scrollIntoView({
      behavior: busy ? "instant" : "smooth"
    });

  }, [messages, progress, busy]);


    async function runTask(task) {

    if (busyRef.current) {
      return;
    }

    busyRef.current = true;

    setBusy(true);

    setError("");

    try {

      await task();

    } catch (err) {

      setError(err.message);

    } finally {

      busyRef.current = false;

      setBusy(false);

      setProgress("");
    }
  }


    async function refreshThreads() {

    const data = await getThreads();

    setThreads(data.threads);
  }


  function newChat() {

    if (busyRef.current) {
      return;
    }

    setThreadId(null);

    setMessages([]);

    setApproval(null);

    setDraft("");

    setError("");
  }


  async function openChat(id) {

    await runTask(async () => {

      const data = await getMessages(id);

      setThreadId(id);

      setMessages(
        data.messages.map(message => ({
          ...message,
          id: crypto.randomUUID()
        }))
      );

      setApproval(data.approval);

      setDraft("");
    });
  }

    async function streamIntoChat(path, payload) {

    const assistantId = crypto.randomUUID();

    setMessages(previous => [
      ...previous,
      {
        id: assistantId,
        role: "assistant",
        content: ""
      }
    ]);

    try {

      await streamRequest(
        path,
        payload,
        (eventType, data) => {

          switch (eventType) {

            case "token":

              setMessages(previous =>
                previous.map(message =>
                  message.id === assistantId
                    ? {
                        ...message,
                        content:
                          message.content + data.text
                      }
                    : message
                )
              );

              break;


            case "tool_call":

              setProgress(
                `Executing ${data.name}...`
              );

              break;


            case "progress":

              setProgress(data.message);

              break;


            case "approval_required":

              setMessages(previous =>
                previous.filter(
                  message => message.id !== assistantId
                )
              );

              setApproval(data.approval);

              break;


            case "done":

              setMessages(previous =>
                previous.map(message =>
                  message.id === assistantId
                    ? {
                        ...message,
                        content: data.answer || ""
                      }
                    : message
                )
              );

              setApproval(null);

              setProgress("");

              break;

            default:
              break;
          }
        }
      );

    } catch (err) {

      setMessages(previous =>
        previous.filter(message =>
          message.id !== assistantId ||
          message.content !== ""
        )
      );

      throw err;
    }
  }


    async function sendMessage(event) {

    event.preventDefault();

    const message = draft.trim();

    if (!message || approval || busyRef.current) {
      return;
    }

    await runTask(async () => {

      let activeId = threadId;

      // First message in a new conversation
      if (!activeId) {

        const data = await createThread();

        activeId = data.thread_id;

        setThreadId(activeId);
      }

      setDraft("");

      setMessages(previous => [
        ...previous,
        {
          id: crypto.randomUUID(),
          role: "user",
          content: message
        }
      ]);

      await streamIntoChat(
        "/chat/stream",
        {
          thread_id: activeId,
          message: message
        }
      );

      await refreshThreads();
    });
  }

    async function handleApproval(decision) {

    if (!approval || !threadId) {
      return;
    }

    await runTask(async () => {

      await streamIntoChat(
        "/approval/stream",
        {
          thread_id: threadId,

          interrupt_id:
            approval.interrupt_id,

          decision: decision
        }
      );

      await refreshThreads();
    });
  }

    async function handleUpload(event) {

    const file = event.target.files?.[0];

    event.target.value = "";

    if (!file) {
      return;
    }

    await runTask(async () => {

      setDocumentStatus("Indexing PDF...");

      try {

        const data = await uploadDocument(file);

        setDocumentStatus(
          `${file.name} — ${data.message}`
        );

      } catch (err) {

        setDocumentStatus("PDF upload failed.");

        throw err;
      }
    });
  }


  async function handleReindex() {

    await runTask(async () => {

      const data = await rebuildIndex();

      setDocumentStatus(data.message);
    });
  }

    return (

    <div className="app">

      {/* Sidebar */}

      <aside className="sidebar">

        <div className="brand">

          <Compass size={28} />

          <h1>Research Desk</h1>

        </div>

        <button
          className="new-chat"
          onClick={newChat}
          disabled={busy}
        >
          <Plus size={18} />
          New research
        </button>

        <h2>Conversations</h2>

        <div className="threads">

          {threads.map(id => (

            <button
              key={id}
              disabled={busy}
              className={
                `thread ${
                  threadId === id ? "active" : ""
                }`
              }
              onClick={() => openChat(id)}
            >

              <MessageSquare size={16} />

              Chat {id.slice(0, 8)}

            </button>

          ))}

        </div>

        {/* Document controls */}

        <div className="documents">

          <h2>Documents</h2>

          <label className="upload">

            <FileUp size={18} />

            Upload PDF

            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleUpload}
              disabled={busy}
            />

          </label>

          <button
            onClick={handleReindex}
            disabled={busy}
          >
            Rebuild index
          </button>

          {documentStatus && (

            <p role="status" className="document-status">
              {documentStatus}
            </p>

          )}

        </div>

      </aside>


      {/* Main Chat Section */}

      <main className="main">

        <header>

          <h2>Research Assistant</h2>

          <span>
            {busy ? "Working..." : "Ready"}
          </span>

        </header>


        {/* Message List */}

        <section className="messages">

          {messages.length === 0 && (

            <div className="welcome">

              <Compass size={48} />

              <h2>What would you like to explore?</h2>

              <p>
                Search the web, analyze documents,
                or start a research task.
              </p>

            </div>

          )}

          {messages.map(message => (

            <article
              key={message.id}
              className={`message ${message.role}`}
            >

              <div className="message-label">
                {message.role === "user"
                  ? "You"
                  : "Research Assistant"}
              </div>

              {message.role === "assistant" ? (

                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    img: () => null,
                    a: ({ node, ...props }) => (
                      <a
                        {...props}
                        target="_blank"
                        rel="noopener noreferrer"
                      />
                    )
                  }}
                >
                  {message.content}
                </ReactMarkdown>

              ) : (

                <p>{message.content}</p>

              )}

            </article>

          ))}


          {/* Agent progress */}

          {progress && (

            <div className="progress" role="status">

              <span className="spinner" />

              {progress}

            </div>

          )}

          {/* Human Approval */}

          {approval && (

            <div className="approval">

              <h3>Approval required</h3>

              <p>
                Review the note before it is saved.
              </p>

              {approvalCalls.map((call, index) => (
                <div
                  className="approval-action"
                  key={call.id || `${call.name}-${index}`}
                >
                  <strong>
                    {call.name === "save_note" ? "Save note" : "Requested action"}
                  </strong>

                  {typeof call.args?.content === "string" && (
                    <p className="approval-note">
                      {call.args.content}
                    </p>
                  )}
                </div>
              ))}

              <div className="approval-buttons">

                <button
                  className="reject"
                  disabled={busy}
                  onClick={() =>
                    handleApproval("reject")
                  }
                >
                  Reject
                </button>

                <button
                  className="approve"
                  disabled={busy}
                  onClick={() =>
                    handleApproval("approve")
                  }
                >
                  Approve
                </button>

              </div>

            </div>

          )}

          {error && (

            <div className="error" role="alert">

              {error}

            </div>

          )}

          <div ref={bottomRef} />

        </section>


        {/* Message Composer */}

        <form
          className="composer"
          onSubmit={sendMessage}
        >

          <textarea
            aria-label="Your research question"
            placeholder="Ask a research question..."
            value={draft}
            onChange={event =>
              setDraft(event.target.value)
            }
            disabled={busy || Boolean(approval)}
            rows={2}
          />

          <button
            type="submit"
            aria-label="Send message"
            disabled={
              busy ||
              !draft.trim() ||
              Boolean(approval)
            }
          >

            <Send size={20} />

          </button>

        </form>

      </main>

    </div>
  );
}

export default App;