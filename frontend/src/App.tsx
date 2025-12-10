import { useState, useRef, useEffect } from 'react'
import './App.css'

// ==================== Types ====================
interface Product {
  sku: string
  name: string
  category: string
  price: number
  stock: number
  type: string
}

interface Order {
  order_id: string
  status: string
  total: number
  type: string
}

interface Customer {
  id: string
  name: string
  email: string
  role: string
  type: string
}

interface ParsedData {
  type: string | null
  data: Product[] | Product | Order[] | Customer | { raw: string } | null
  raw: string
}

interface ToolCall {
  tool: string
  arguments: Record<string, unknown>
  parsed: ParsedData
}

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  toolData?: ToolCall[]
  timestamp: Date
}

interface SelectedItem {
  product: Product
  quantity: number
}

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

// ==================== Components ====================

// Product Card with Checkbox
function ProductCard({ 
  product, 
  isSelected, 
  quantity,
  onToggle, 
  onQuantityChange 
}: { 
  product: Product
  isSelected: boolean
  quantity: number
  onToggle: (product: Product) => void
  onQuantityChange: (sku: string, qty: number) => void
}) {
  return (
    <div className={`product-card ${isSelected ? 'selected' : ''}`} onClick={() => onToggle(product)}>
      <div className="product-checkbox">
        <input 
          type="checkbox" 
          checked={isSelected} 
          onChange={() => onToggle(product)}
          onClick={(e) => e.stopPropagation()}
        />
      </div>
      <div className="product-body">
        <div className="product-header">
          <span className="product-sku">{product.sku}</span>
          <span className={`stock-badge ${product.stock > 10 ? 'in-stock' : product.stock > 0 ? 'low-stock' : 'out-of-stock'}`}>
            {product.stock > 10 ? `${product.stock} in stock` : product.stock > 0 ? `Only ${product.stock} left` : 'Out of stock'}
          </span>
        </div>
        <h3 className="product-name">{product.name}</h3>
        <div className="product-footer">
          <span className="product-category">{product.category}</span>
          <span className="product-price">${product.price.toFixed(2)}</span>
        </div>
        {isSelected && (
          <div className="quantity-selector" onClick={(e) => e.stopPropagation()}>
            <button 
              className="qty-btn" 
              onClick={() => onQuantityChange(product.sku, Math.max(1, quantity - 1))}
              disabled={quantity <= 1}
            >
              −
            </button>
            <span className="qty-value">{quantity}</span>
            <button 
              className="qty-btn" 
              onClick={() => onQuantityChange(product.sku, Math.min(product.stock, quantity + 1))}
              disabled={quantity >= product.stock}
            >
              +
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

// Product Grid Component
function ProductGrid({ 
  products, 
  selectedItems,
  onToggle,
  onQuantityChange
}: { 
  products: Product[]
  selectedItems: Map<string, SelectedItem>
  onToggle: (product: Product) => void
  onQuantityChange: (sku: string, qty: number) => void
}) {
  return (
    <div className="products-container">
      <div className="products-header">
        <span className="products-count">{products.length} products found</span>
        <span className="products-hint">Click to select items</span>
      </div>
      <div className="product-grid">
        {products.map((product) => (
          <ProductCard 
            key={product.sku} 
            product={product}
            isSelected={selectedItems.has(product.sku)}
            quantity={selectedItems.get(product.sku)?.quantity || 1}
            onToggle={onToggle}
            onQuantityChange={onQuantityChange}
          />
        ))}
      </div>
    </div>
  )
}

// Order Card Component  
function OrderCard({ order, onViewDetails }: { order: Order; onViewDetails: (orderId: string) => void }) {
  const statusColors: Record<string, string> = {
    draft: '#6b7280',
    submitted: '#f59e0b',
    approved: '#3b82f6',
    fulfilled: '#10b981',
    cancelled: '#ef4444'
  }
  
  return (
    <div className="order-card" onClick={() => onViewDetails(order.order_id)}>
      <div className="order-header">
        <span className="order-id">#{order.order_id.slice(0, 8)}</span>
        <span 
          className="order-status" 
          style={{ backgroundColor: statusColors[order.status.toLowerCase()] || '#6b7280' }}
        >
          {order.status}
        </span>
      </div>
      <div className="order-total">
        Total: <strong>${order.total.toFixed(2)}</strong>
      </div>
      <button className="view-details-btn">View Details →</button>
    </div>
  )
}

// Customer Card Component
function CustomerCard({ customer }: { customer: Customer }) {
  return (
    <div className="customer-card">
      <div className="customer-avatar">
        {customer.name?.charAt(0)?.toUpperCase() || 'U'}
      </div>
      <div className="customer-info">
        <h4>{customer.name}</h4>
        <p className="customer-email">{customer.email}</p>
        <span className={`customer-role ${customer.role?.toLowerCase()}`}>{customer.role}</span>
      </div>
    </div>
  )
}

// Selection Sidebar
function SelectionSidebar({ 
  selectedItems, 
  onRemove, 
  onQuantityChange,
  onClearAll,
  onAction
}: { 
  selectedItems: Map<string, SelectedItem>
  onRemove: (sku: string) => void
  onQuantityChange: (sku: string, qty: number) => void
  onClearAll: () => void
  onAction: (action: string) => void
}) {
  const items = Array.from(selectedItems.values())
  const subtotal = items.reduce((sum, item) => sum + (item.product.price * item.quantity), 0)
  const itemCount = items.reduce((sum, item) => sum + item.quantity, 0)

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <h3>Selection ({itemCount} items)</h3>
        <button className="clear-btn" onClick={onClearAll}>Clear all</button>
      </div>
      
      <div className="sidebar-items">
        {items.map(({ product, quantity }) => (
          <div key={product.sku} className="sidebar-item">
            <div className="sidebar-item-info">
              <span className="sidebar-item-name">{product.name}</span>
              <span className="sidebar-item-sku">{product.sku}</span>
            </div>
            <div className="sidebar-item-controls">
              <div className="mini-qty-selector">
                <button onClick={() => onQuantityChange(product.sku, Math.max(1, quantity - 1))}>−</button>
                <span>{quantity}</span>
                <button onClick={() => onQuantityChange(product.sku, Math.min(product.stock, quantity + 1))}>+</button>
              </div>
              <span className="sidebar-item-price">${(product.price * quantity).toFixed(2)}</span>
              <button className="remove-btn" onClick={() => onRemove(product.sku)}>×</button>
            </div>
          </div>
        ))}
      </div>

      <div className="sidebar-summary">
        <div className="summary-row">
          <span>Subtotal</span>
          <span className="summary-value">${subtotal.toFixed(2)}</span>
        </div>
        <div className="summary-row total">
          <span>Total</span>
          <span className="summary-value">${subtotal.toFixed(2)}</span>
        </div>
      </div>

      <div className="sidebar-actions">
        <button className="action-btn primary" onClick={() => onAction('order')}>
          Place Order
        </button>
        <button className="action-btn secondary" onClick={() => onAction('details')}>
          Get Details
        </button>
        <button className="action-btn secondary" onClick={() => onAction('compare')}>
          Compare Items
        </button>
      </div>
    </aside>
  )
}

// Tool Data Renderer
function ToolDataRenderer({ 
  toolData, 
  selectedItems,
  onToggleProduct,
  onQuantityChange,
  onViewOrderDetails
}: { 
  toolData: ToolCall[]
  selectedItems: Map<string, SelectedItem>
  onToggleProduct: (product: Product) => void
  onQuantityChange: (sku: string, qty: number) => void
  onViewOrderDetails: (orderId: string) => void
}) {
  return (
    <div className="tool-data-container">
      {toolData.map((call, idx) => {
        const { parsed } = call
        
        if (!parsed.data) return null
        
        if (parsed.type === 'products' && Array.isArray(parsed.data)) {
          return (
            <div key={idx} className="tool-result">
              <ProductGrid 
                products={parsed.data as Product[]} 
                selectedItems={selectedItems}
                onToggle={onToggleProduct}
                onQuantityChange={onQuantityChange}
              />
            </div>
          )
        }
        
        if (parsed.type === 'product' && !Array.isArray(parsed.data)) {
          const product = parsed.data as Product
          return (
            <div key={idx} className="tool-result single-product">
              <div className="product-detail-card">
                <div className="product-detail-header">
                  <h3>{product.name}</h3>
                  <span className="product-sku">{product.sku}</span>
                </div>
                <div className="product-detail-body">
                  <div className="detail-row">
                    <span className="detail-label">Category</span>
                    <span className="detail-value">{product.category}</span>
                  </div>
                  <div className="detail-row">
                    <span className="detail-label">Price</span>
                    <span className="detail-value price">${product.price.toFixed(2)}</span>
                  </div>
                  <div className="detail-row">
                    <span className="detail-label">Stock</span>
                    <span className={`detail-value ${product.stock > 10 ? 'in-stock' : 'low-stock'}`}>
                      {product.stock} units
                    </span>
                  </div>
                </div>
                <button 
                  className="add-to-selection-btn"
                  onClick={() => onToggleProduct(product)}
                >
                  {selectedItems.has(product.sku) ? '✓ Selected' : '+ Add to Selection'}
                </button>
              </div>
            </div>
          )
        }
        
        if (parsed.type === 'orders' && Array.isArray(parsed.data)) {
          return (
            <div key={idx} className="tool-result">
              <div className="orders-header">
                <span>{(parsed.data as Order[]).length} orders found</span>
              </div>
              <div className="orders-grid">
                {(parsed.data as Order[]).map((order) => (
                  <OrderCard 
                    key={order.order_id} 
                    order={order} 
                    onViewDetails={onViewOrderDetails}
                  />
                ))}
              </div>
            </div>
          )
        }
        
        if (parsed.type === 'customer') {
          return (
            <div key={idx} className="tool-result">
              <CustomerCard customer={parsed.data as Customer} />
            </div>
          )
        }
        
        if (parsed.type === 'order_confirmation') {
          return (
            <div key={idx} className="tool-result">
              <div className="order-confirmation">
                <div className="confirmation-icon">OK</div>
                <h3>Order Placed Successfully!</h3>
                <pre className="confirmation-details">{(parsed.data as { raw: string }).raw}</pre>
              </div>
            </div>
          )
        }
        
        return null
      })}
    </div>
  )
}

// Message Component
function MessageBubble({ 
  message, 
  selectedItems,
  onToggleProduct,
  onQuantityChange,
  onViewOrderDetails
}: { 
  message: Message
  selectedItems: Map<string, SelectedItem>
  onToggleProduct: (product: Product) => void
  onQuantityChange: (sku: string, qty: number) => void
  onViewOrderDetails: (orderId: string) => void
}) {
  return (
    <div className={`message ${message.role}`}>
      <div className="message-avatar">
        {message.role === 'user' ? 'U' : 'AI'}
      </div>
      <div className="message-body">
        {/* Render tool data first if present */}
        {message.toolData && message.toolData.length > 0 && (
          <ToolDataRenderer 
            toolData={message.toolData}
            selectedItems={selectedItems}
            onToggleProduct={onToggleProduct}
            onQuantityChange={onQuantityChange}
            onViewOrderDetails={onViewOrderDetails}
          />
        )}
        <div className="message-text">
          {message.content}
        </div>
        <span className="message-time">
          {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </span>
      </div>
    </div>
  )
}

// Quick Actions Bar
function QuickActions({ onAction }: { onAction: (action: string) => void }) {
  const actions = [
    { id: 'monitors', label: 'Monitors', query: 'Show me all monitors' },
    { id: 'computers', label: 'Computers', query: 'Show me all computers' },
    { id: 'printers', label: 'Printers', query: 'Show me all printers' },
    { id: 'orders', label: 'My Orders', query: 'Show my recent orders' },
  ]

  return (
    <div className="quick-actions">
      {actions.map((action) => (
        <button 
          key={action.id} 
          className="quick-action-btn"
          onClick={() => onAction(action.query)}
        >
          {action.label}
        </button>
      ))}
    </div>
  )
}

// ==================== Main App ====================
function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [selectedItems, setSelectedItems] = useState<Map<string, SelectedItem>>(new Map())
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const sendMessage = async (messageText: string) => {
    if (!messageText.trim() || loading) return

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: 'user',
      content: messageText.trim(),
      timestamp: new Date()
    }
    
    setInput('')
    setMessages(prev => [...prev, userMessage])
    setLoading(true)

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: messageText,
          session_id: sessionId,
        }),
      })

      if (!response.ok) {
        throw new Error('Failed to send message')
      }

      const data = await response.json()
      setSessionId(data.session_id)
      
      const assistantMessage: Message = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: data.response,
        toolData: data.tool_data,
        timestamp: new Date()
      }
      
      setMessages(prev => [...prev, assistantMessage])
    } catch (error) {
      console.error('Error:', error)
      const errorMessage: Message = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    sendMessage(input)
  }

  const handleQuickAction = (query: string) => {
    sendMessage(query)
  }

  const toggleProductSelection = (product: Product) => {
    setSelectedItems(prev => {
      const newMap = new Map(prev)
      if (newMap.has(product.sku)) {
        newMap.delete(product.sku)
      } else {
        newMap.set(product.sku, { product, quantity: 1 })
      }
      return newMap
    })
  }

  const updateQuantity = (sku: string, quantity: number) => {
    setSelectedItems(prev => {
      const newMap = new Map(prev)
      const item = newMap.get(sku)
      if (item) {
        newMap.set(sku, { ...item, quantity })
      }
      return newMap
    })
  }

  const removeFromSelection = (sku: string) => {
    setSelectedItems(prev => {
      const newMap = new Map(prev)
      newMap.delete(sku)
      return newMap
    })
  }

  const clearSelection = () => {
    setSelectedItems(new Map())
  }

  const handleSelectionAction = (action: string) => {
    const items = Array.from(selectedItems.values())
    if (items.length === 0) return

    const itemsList = items.map(i => `${i.quantity}x ${i.product.name} (${i.product.sku})`).join(', ')
    
    switch (action) {
      case 'order':
        sendMessage(`I want to place an order for: ${itemsList}`)
        break
      case 'details':
        const skus = items.map(i => i.product.sku).join(', ')
        sendMessage(`Give me more details about these products: ${skus}`)
        break
      case 'compare':
        sendMessage(`Compare these products for me: ${itemsList}`)
        break
    }
  }

  const handleViewOrderDetails = (orderId: string) => {
    sendMessage(`Show me the details for order ${orderId}`)
  }

  const resetChat = async () => {
    if (sessionId) {
      try {
        await fetch(`${API_URL}/reset?session_id=${sessionId}`, {
          method: 'POST',
        })
      } catch (error) {
        console.error('Error resetting session:', error)
      }
    }
    setMessages([])
    setSessionId(null)
    setSelectedItems(new Map())
  }

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-brand">
          <div className="logo">S</div>
          <div className="brand-text">
            <h1>Showcase Shop</h1>
            <p>AI-powered shopping assistant</p>
          </div>
        </div>
        <div className="header-actions">
          <button onClick={resetChat} className="reset-btn">
            New Chat
          </button>
        </div>
      </header>

      {/* Main Content */}
      <div className="main-content">
        {/* Chat Area */}
        <main className="chat-area">
          <div className="messages-container">
            {messages.length === 0 ? (
              <div className="welcome-screen">
                <div className="welcome-content">
                  <div className="welcome-icon">S</div>
                  <h2>Welcome to Showcase Shop</h2>
                  <p>I'm here to help you find the perfect computer products, track orders, and assist with your purchases.</p>
                  
                  <div className="capabilities">
                    <div className="capability">
                      <div className="capability-icon">1</div>
                      <div>
                        <h4>Browse Products</h4>
                        <p>Explore monitors, computers, printers & more</p>
                      </div>
                    </div>
                    <div className="capability">
                      <div className="capability-icon">2</div>
                      <div>
                        <h4>Track Orders</h4>
                        <p>Check order status and history</p>
                      </div>
                    </div>
                    <div className="capability">
                      <div className="capability-icon">3</div>
                      <div>
                        <h4>Place Orders</h4>
                        <p>Select products and create orders easily</p>
                      </div>
                    </div>
                  </div>

                  <p className="try-text">Try these quick actions:</p>
                  <QuickActions onAction={handleQuickAction} />
                </div>
              </div>
            ) : (
              <div className="messages">
                {messages.map((msg) => (
                  <MessageBubble 
                    key={msg.id} 
                    message={msg}
                    selectedItems={selectedItems}
                    onToggleProduct={toggleProductSelection}
                    onQuantityChange={updateQuantity}
                    onViewOrderDetails={handleViewOrderDetails}
                  />
                ))}
                
                {loading && (
                  <div className="message assistant">
                    <div className="message-avatar">AI</div>
                    <div className="message-body">
                      <div className="typing-indicator">
                        <span></span>
                        <span></span>
                        <span></span>
                      </div>
                    </div>
                  </div>
                )}
                
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>

          {/* Input Area */}
          <div className="input-area">
            {messages.length > 0 && (
              <QuickActions onAction={handleQuickAction} />
            )}
            <form onSubmit={handleSubmit} className="input-form">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about products, orders, or get help..."
                disabled={loading}
              />
              <button type="submit" disabled={loading || !input.trim()}>
                <span className="send-icon">➤</span>
              </button>
            </form>
          </div>
        </main>

        {/* Selection Sidebar - only show when items selected */}
        {selectedItems.size > 0 && (
          <SelectionSidebar 
            selectedItems={selectedItems}
            onRemove={removeFromSelection}
            onQuantityChange={updateQuantity}
            onClearAll={clearSelection}
            onAction={handleSelectionAction}
          />
        )}
      </div>
    </div>
  )
}

export default App

