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