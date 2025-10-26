import { useState } from 'react'
import axios from 'axios'

function App() {
  const [message, setMessage] = useState('')
  const [reply, setReply] = useState('')

  const sendChat = async () => {
    const res = await axios.post('http://127.0.0.1:8000/api/v1/chat', {
      business_id: "demo",
      message
    })
    setReply(res.data.reply)
  }

  return (
    <div style={{ padding: 30 }}>
      <h1>LocalBot Admin Panel</h1>
      <textarea
        value={message}
        onChange={e => setMessage(e.target.value)}
        rows={4}
        cols={50}
      />
      <br />
      <button onClick={sendChat}>Send</button>
      <p><b>Bot:</b> {reply}</p>
    </div>
  )
}

export default App
