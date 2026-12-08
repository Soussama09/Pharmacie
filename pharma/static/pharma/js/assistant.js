(() => {
  const widget = document.getElementById("assistant-widget");
  const form = document.getElementById("assistant-form");
  const input = document.getElementById("assistant-input");
  const messagesElement = document.getElementById("assistant-messages");
  const statusElement = document.getElementById("assistant-status");

  if (!widget || !form || !input || !messagesElement || !statusElement) return;

  const suggestions = widget.querySelectorAll("[data-chat-suggestion]");
  const messages = [];
  const submitButton = form.querySelector('button[type="submit"]');
  const csrfToken = form.querySelector('[name="csrfmiddlewaretoken"]').value;
  const language = document.documentElement.lang;
  const text = language === "ar" ? {
    thinking: "المساعد يفكر…",
    sending: "جارٍ الإرسال…",
    unavailable: "المساعد غير متاح مؤقتاً.",
    connectionFailed: "تعذر الاتصال بالمساعد. حاول مرة أخرى.",
  } : language === "en" ? {
    thinking: "The assistant is thinking…",
    sending: "Sending…",
    unavailable: "The assistant is temporarily unavailable.",
    connectionFailed: "Could not reach the assistant. Please try again.",
  } : {
    thinking: "L’assistant réfléchit…",
    sending: "Envoi…",
    unavailable: "L’assistant est momentanément indisponible.",
    connectionFailed: "Impossible de joindre l’assistant. Réessayez.",
  };

  function appendMessage(text, className) {
    const bubble = document.createElement("p");
    bubble.className = `assistant-bubble ${className}`;
    bubble.textContent = text;
    messagesElement.appendChild(bubble);
    messagesElement.scrollTop = messagesElement.scrollHeight;
  }

  suggestions.forEach((suggestion) => {
    suggestion.addEventListener("click", () => {
      if (input.disabled) return;
      input.value = suggestion.dataset.chatSuggestion || "";
      form.requestSubmit();
    });
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const question = input.value.trim();
    if (!question) {
      input.focus();
      return;
    }

    const lastMessage = messages[messages.length - 1];
    const retryingLastQuestion = lastMessage
      && lastMessage.role === "user"
      && lastMessage.content === question;
    if (!retryingLastQuestion) {
      messages.push({ role: "user", content: question });
      appendMessage(question, "assistant-question");
    }

    input.value = "";
    input.disabled = true;
    submitButton.disabled = true;
    suggestions.forEach((suggestion) => {
      suggestion.disabled = true;
    });
    const submitLabel = submitButton.textContent;
    submitButton.textContent = text.sending;
    widget.setAttribute("aria-busy", "true");
    statusElement.textContent = text.thinking;

    try {
      const response = await fetch(widget.dataset.endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({ messages: messages.slice(-8) }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || text.unavailable);

      messages.push({ role: "assistant", content: result.answer });
      appendMessage(result.answer, "assistant-reply");
      statusElement.textContent = "";
    } catch (error) {
      statusElement.textContent = error.message || text.connectionFailed;
      if (!input.value) input.value = question;
    } finally {
      input.disabled = false;
      submitButton.disabled = false;
      suggestions.forEach((suggestion) => {
        suggestion.disabled = false;
      });
      submitButton.textContent = submitLabel;
      widget.removeAttribute("aria-busy");
      input.focus();
    }
  });
})();
