const API_URL =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";


async function request(path, options = {}) {

  const response = await fetch(
    `${API_URL}${path}`,
    options
  );

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {

    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : `Request failed: ${response.status}`
    );
  }

  return data;
}


export function createThread() {

  return request("/threads", {
    method: "POST"
  });
}


export function getThreads() {

  return request("/threads");
}


export function getMessages(threadId) {

  return request(
    `/threads/${encodeURIComponent(threadId)}/messages`
  );
}


export function uploadDocument(file) {

  const formData = new FormData();

  formData.append("file", file);

  return request("/upload", {
    method: "POST",
    body: formData
  });
}


export function rebuildIndex() {

  return request("/index", {
    method: "POST"
  });
}


export async function streamRequest(
  path,
  payload,
  onEvent
) {

  const response = await fetch(
    `${API_URL}${path}`,
    {
      method: "POST",

      headers: {
        "Content-Type": "application/json"
      },

      body: JSON.stringify(payload)
    }
  );

  if (!response.ok || !response.body) {

    throw new Error(
      `Unable to start stream: ${response.status}`
    );
  }

  const reader = response.body.getReader();

  const decoder = new TextDecoder();

  let buffer = "";

  let receivedTerminalEvent = false;

  try {

    while (true) {

      const { value, done } = await reader.read();

      if (done) {

        buffer += decoder.decode();

      } else {

        buffer += decoder.decode(
          value,
          { stream: true }
        );
      }

      let boundary;

      while (
        (boundary = buffer.indexOf("\n\n")) !== -1
      ) {

        const frame = buffer.slice(0, boundary);

        buffer = buffer.slice(boundary + 2);

        let eventType = "message";

        const dataLines = [];

        for (const line of frame.split("\n")) {

          if (line.startsWith("event:")) {

            eventType = line.slice(6).trim();

          } else if (line.startsWith("data:")) {

            dataLines.push(
              line.slice(5).trimStart()
            );
          }
        }

        if (dataLines.length === 0) {
          continue;
        }

        const data = JSON.parse(
          dataLines.join("\n")
        );

        if (eventType === "error") {

          throw new Error(data.message);
        }

        if (
          eventType === "done" ||
          eventType === "approval_required"
        ) {

          receivedTerminalEvent = true;
        }

        onEvent(eventType, data);
      }

      if (done) {
        break;
      }
    }

    if (!receivedTerminalEvent) {

      throw new Error(
        "Stream ended before execution completed."
      );
    }

  } finally {

    await reader.cancel().catch(() => {});

    reader.releaseLock();
  }
}