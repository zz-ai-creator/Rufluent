import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, MenuButton, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const theme = window.dark ? webDarkTheme : webLightTheme
const glyph = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true"><path fill="currentColor" d="M4 4H16V16H4Z"/></svg>
const appearances = ['secondary', 'primary', 'outline', 'subtle', 'transparent']
const titles = ['Archive', 'Accounts', 'Publish', 'Versions', 'Pin', 'Details',
                'הודעות', 'שליחה', 'גרסאות', 'סימון', 'פרטים', 'פעולות']
window.events = []
const controls = [
  ['Manage shared projects', 'secondary', 'medium', 'rounded'],
  ['Publish changes', 'primary', 'large', 'circular'],
  ['Project notifications', 'outline', 'medium', 'square'],
  ['Review versions', 'subtle', 'small', 'rounded'],
  ['Team activity', 'transparent', 'large', 'rounded'],
  ['פרויקטים משותפים', 'secondary', 'large', 'square'],
  ['إرسال التغييرات', 'primary', 'small', 'rounded'],
  ['הגדרות עבור פרויקט 2026', 'outline', 'medium', 'rounded'],
  ['مراجعة الإصدارات السابقة', 'subtle', 'medium', 'circular'],
  ['פעילות הצוות', 'transparent', 'small', 'square'],
]

function Activation() {
  const [active,setActive] = React.useState(-1)
  const [history,setHistory] = React.useState('')
  function toggle(i) {
    window.events.push(i)
    setHistory(s=>s+i)
    setActive(current=>current===i ? -1 : i)
  }
  return <FluentProvider theme={theme} style={{display:'flex',flexDirection:'column',gap:12,
    padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex',gap:20}}>
      {['ltr','rtl'].map((dir,n)=>
        <FluentProvider key={dir} theme={theme} dir={dir} style={{display:'flex',flexDirection:'column',width:200,gap:10}}>
          {controls.slice(5*n,5*n+5).map(([title,appearance,size,shape],j)=>{
            const i = 5*n+j
            return <MenuButton key={title} appearance={appearance} size={size} shape={shape} icon={glyph}
              aria-expanded={active===i} aria-label={n===0 ? title+' menu' : 'תפריט '+title}
              onClick={()=>toggle(i)}>{title}</MenuButton>
          })}
        </FluentProvider>)}
    </div>
    <span>Events {history}.</span>
  </FluentProvider>
}

function Sample() {
  const [history, setHistory] = React.useState('')
  function record(i) {
    window.events.push(i)
    setHistory(s => s + i)
  }
  return <FluentProvider theme={theme} style={{display:'flex', flexDirection:'column', gap:12,
    padding:20, boxSizing:'border-box', height:'100vh'}}>
    <div style={{display:'flex',gap:20}}>
      {['ltr','rtl'].map((dir, n) =>
        <FluentProvider key={dir} dir={dir} theme={theme} style={{display:'flex',flexDirection:'column',width:200,gap:10}}>
          {titles.slice(n*6,n*6+6).map((title,j) => {
            const i = n*6+j
            return <MenuButton key={title} icon={glyph} aria-expanded={n===1 && i!==11}
              aria-label={n===0 ? title+' menu' : 'תפריט '+title}
              appearance={appearances[i-1-n*5] || 'secondary'}
              disabled={[0,3,8].includes(i)} disabledFocusable={i>0 && i<11}
              onClick={()=>record(i)}>{title}</MenuButton>
          })}
        </FluentProvider>)}
    </div>
    <span>Events {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(window.activation ? <Activation/> : <Sample/>)
