const sendBtn = document.getElementById("sendBtn");
const userInput = document.getElementById("userInput");
const chatBox = document.getElementById("chatBox");

sendBtn.addEventListener("click", async () => {
    const message = userInput.value.trim();
    if (!message) return;

    // Show user's message
    const userMsgDiv = document.createElement("div");
    userMsgDiv.textContent = "You: " + message;
    chatBox.appendChild(userMsgDiv);

    try {
        // Send message to backend
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ user_message: message })
        });

        const data = await response.json();
        const botMsgDiv = document.createElement("div");
        botMsgDiv.textContent = "Bot: " + data.bot_reply;
        chatBox.appendChild(botMsgDiv);
    } catch (err) {
        const errorDiv = document.createElement("div");
        errorDiv.textContent = "Error contacting bot: " + err;
        chatBox.appendChild(errorDiv);
    }

    userInput.value = "";
});
