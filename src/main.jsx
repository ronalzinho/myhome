import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { HashRouter } from 'react-router-dom'
import './index.css'
import App from './App.jsx'
import { SavedProvider } from './context/SavedProvider'

// HashRouter: 주소가 /#/... 형태라 Cloudflare 같은 정적 호스팅에서도 새로고침이 안전해요.
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <HashRouter>
      <SavedProvider>
        <App />
      </SavedProvider>
    </HashRouter>
  </StrictMode>,
)
