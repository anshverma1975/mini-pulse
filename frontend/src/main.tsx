import { ReactLenis } from 'lenis/react'
import 'lenis/dist/lenis.css'
import { createRoot } from 'react-dom/client'
import App from './App'
import './style.css'

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches

createRoot(document.getElementById('root')!).render(
  <>
    {!calm && <ReactLenis root options={{ lerp: 0.09, anchors: true }} />}
    <div className="grain" aria-hidden="true" />
    <App />
  </>,
)
