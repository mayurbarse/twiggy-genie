
import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import {
  Send, ShoppingBag, Utensils, Bot, User, RefreshCw,
  MapPin, Leaf, CheckCircle2, AlertCircle
} from 'lucide-react'
import './App.css'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
})

export default function App() {
  const [token, setToken] = useState('')
  const [diet, setDiet] = useState('veg')
  const [city, setCity] = useState('Nagpur')
  const [budget, setBudget] = useState(500)
  const [allergens, setAllergens] = useState('')
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: "Hey! I'm Twiggy Genie 🌿 Your AI food ordering assistant. Tell me what you're craving, and I'll find the best options for you."
    }
  ])
  const [input, setInput] = useState('')
  const [cart, setCart] = useState(null)
  const [toolCalls, setToolCalls] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    createSession()
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function createSession() {
    try {
      const response = await api.post('/api/eval/token', {
        diet,
        allergens: allergens.split(',').map(x => x.trim()).filter(Boolean),
        city,
        budget: Number(budget)
      })
      const newToken = response.data.token
      setToken(newToken)
      await loadCart(newToken)
      setError('')
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not connect to backend. Make sure it is running on port 8000.')
    }
  }

  async function loadCart(authToken = token) {
    if (!authToken) return
    try {
      const response = await api.get('/api/cart', {
        headers: { Authorization: `Bearer ${authToken}` }
      })
      setCart(response.data)
    } catch (err) {
      console.error('Cart load failed:', err)
    }
  }


  async function sendMessage(event) {
    event?.preventDefault()
    const message = input.trim()
    if (!message || loading) return

    if (!token) {
      setError('Your session is not ready. Please create a session.')
      return
    }

    const updatedMessages = [...messages, { role: 'user', content: message }]
    setMessages(updatedMessages)
    setInput('')
    setLoading(true)
    setError('')
    setToolCalls([])

    try {
      const history = updatedMessages.slice(-12, -1).map(item => ({
        role: item.role,
        content: item.content
      }))

      const response = await api.post('/api/agent/chat', {
        message,
        history
      }, {
        headers: { Authorization: `Bearer ${token}` }
      })

      const data = response.data
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: data.response || 'I could not generate a response.'
      }])
      setToolCalls(data.tool_calls || [])
      await loadCart()
    } catch (err) {
      const detail = err.response?.data?.detail || 'Something went wrong. Check that the backend and MCP server are running.'
      setError(detail)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `Sorry, I hit an error: ${detail}`
      }])
    } finally {
      setLoading(false)
    }
  }

  function formatPrice(value) {
    const number = Number(value || 0)
    return `₹${number.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
  }

  function cartItems() {
    if (!cart) return []
    if (Array.isArray(cart)) return cart
    return cart.items || cart.cart?.items || []
  }

  const items = cartItems()
  const cartTotal = cart?.total ?? cart?.total_amount ?? cart?.cart?.total ?? 0

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon"><Utensils size={21} /></div>
          <div>
            <h1>twiggy<span>genie</span></h1>
            <p>AI-powered food ordering</p>
          </div>
        </div>
        <div className="connection">
          <span className={token ? 'status-dot online' : 'status-dot'} />
          {token ? 'Connected' : 'Connecting...'}
        </div>
      </header>

      <main className="workspace">
        <aside className="sidebar">
          <section className="panel profile-panel">
            <div className="panel-heading">
              <div className="heading-icon"><User size={17} /></div>
              <h2>Your preferences</h2>
            </div>

            <label>Delivery city</label>
            <div className="field-with-icon">
              <MapPin size={16} />
              <input value={city} onChange={e => setCity(e.target.value)} />
            </div>

            <label>Food preference</label>
            <select value={diet} onChange={e => setDiet(e.target.value)}>
              <option value="veg">Vegetarian</option>
              <option value="jain">Jain</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="nonveg">Non-vegetarian</option>
            </select>

            <label>Allergens (comma separated)</label>
            <input
              value={allergens}
              onChange={e => setAllergens(e.target.value)}
              placeholder="e.g. peanuts, dairy"
            />

            <label>Budget per order</label>
            <div className="budget-input">
              <span>₹</span>
              <input
                type="number"
                min="1"
                value={budget}
                onChange={e => setBudget(e.target.value)}
              />
            </div>

            <button className="secondary-button" onClick={createSession}>
              <RefreshCw size={15} /> Apply & start new session
            </button>
            <p className="small-note">Applying preferences creates a fresh, isolated session.</p>
          </section>

          <section className="panel cart-panel">
            <div className="panel-heading">
              <div className="heading-icon"><ShoppingBag size={17} /></div>
              <h2>Your cart</h2>
              <span className="item-count">{items.reduce((sum, item) => sum + Number(item.quantity || 1), 0)}</span>
            </div>

            {items.length === 0 ? (
              <div className="empty-cart">
                <ShoppingBag size={27} />
                <p>Your cart is empty</p>
                <span>Ask Genie to find something delicious.</span>
              </div>
            ) : (
              <div className="cart-items">
                {items.map((item, index) => (
                  <div className="cart-item" key={item.id || item.dish_id || index}>
                    <div>
                      <strong>{item.dish_name || item.name || item.dish?.name || 'Dish'}</strong>
                      <span>Qty: {item.quantity || 1}</span>
                    </div>
                    <b>{formatPrice(item.subtotal ?? (Number(item.unit_price || item.price || 0) * Number(item.quantity || 1)))}</b>
                  </div>
                ))}
                <div className="cart-total">
                  <span>Cart total</span>
                  <strong>{formatPrice(cartTotal || items.reduce((sum, item) => sum + Number(item.unit_price || item.price || 0) * Number(item.quantity || 1), 0))}</strong>
                </div>
              </div>
            )}
            <button className="refresh-cart" onClick={() => loadCart()}>
              <RefreshCw size={14} /> Refresh cart
            </button>
          </section>
        </aside>

        <section className="chat-panel">
          <div className="chat-header">
            <div className="genie-avatar"><Bot size={22} /></div>
            <div>
              <h2>Chat with Genie</h2>
              <p><span className="status-dot online" /> Ready to take your order</p>
            </div>
          </div>

          <div className="messages">
            {messages.map((message, index) => (
              <div className={`message-row ${message.role}`} key={index}>
                <div className="message-avatar">
                  {message.role === 'assistant' ? <Bot size={17} /> : <User size={17} />}
                </div>
                <div className="message-bubble">
                  <span className="message-author">{message.role === 'assistant' ? 'Twiggy Genie' : 'You'}</span>
                  <p>{message.content}</p>
                </div>
              </div>
            ))}
            {loading && (
              <div className="message-row assistant">
                <div className="message-avatar"><Bot size={17} /></div>
                <div className="message-bubble typing">
                  <span className="typing-dots"><i /><i /><i /></span>
                  Genie is thinking...
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {error && <div className="error-banner"><AlertCircle size={16} />{error}</div>}

          <form className="chat-input-area" onSubmit={sendMessage}>
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              placeholder="Try: Find vegetarian pizza in Nagpur under ₹300..."
              disabled={loading || !token}
            />
            <button type="submit" disabled={loading || !input.trim() || !token}>
              <Send size={18} />
            </button>
          </form>
          <p className="input-hint">Genie will preview your order and ask for confirmation before placing it.</p>
        </section>

        <aside className="tools-panel">
          <div className="panel-heading">
            <div className="heading-icon"><CheckCircle2 size={17} /></div>
            <h2>Live tool activity</h2>
          </div>
          <p className="tools-description">MCP tools used by Genie appear here.</p>
          {toolCalls.length === 0 ? (
            <div className="empty-tools">
              <div className="tool-illustration"><Bot size={25} /></div>
              <p>Waiting for activity</p>
              <span>Send a message to see Genie use its tools.</span>
            </div>
          ) : (
            <div className="tool-list">
              {toolCalls.map((tool, index) => (
                <div className="tool-card" key={index}>
                  <div className="tool-card-top">
                    <code>{tool.name || tool.tool || 'MCP tool'}</code>
                    <span className={tool.status === 'success' ? 'tool-success' : 'tool-status'}>
                      {tool.status || 'completed'}
                    </span>
                  </div>
                  {tool.arguments && <pre>{JSON.stringify(tool.arguments, null, 2)}</pre>}
                  {tool.input && <pre>{JSON.stringify(tool.input, null, 2)}</pre>}
                  {tool.result && <p className="tool-result">{typeof tool.result === 'string' ? tool.result : JSON.stringify(tool.result)}</p>}
                </div>
              ))}
            </div>
          )}
          <div className="mcp-footer">
            <span className="status-dot online" /> MCP connection via backend
          </div>
        </aside>
      </main>
      <footer className="footer">
        <Leaf size={14} /> Twiggy Genie <span>·</span> Smart food ordering, powered by AI and MCP
      </footer>
    </div>
  )
}





