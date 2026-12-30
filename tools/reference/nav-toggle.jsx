import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,FluentProvider,Nav,NavItem,SplitNavItem,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Sample(){
  const [history,record]=React.useState('')
  const [calendar,setCalendar]=React.useState(false)
  function toggle(label, code, props={}){
    return {
      ...props,
      'aria-label': 'Pin '+label,
      onClick: event => {
        const next=event.currentTarget.getAttribute('aria-pressed')!=='true'
        if(code==='d') event.preventDefault()
        const change=event.defaultPrevented?'':next?'+':'-'
        record(v=>v+code+change)
        if(code==='c'&&!event.defaultPrevented) setCalendar(next)
      }
    }
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{height:'100vh',display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:20,boxSizing:'border-box'}}>
    <Button>Before</Button>
    <nav aria-label="Workspace" style={{width:240}}>
      <Nav defaultSelectedValue="H" onNavItemSelect={(_,data)=>record(v=>v+data.value)}>
        <NavItem value="H">Home</NavItem>
        <SplitNavItem navItem={{value:'B'}} toggleButton={toggle('budget','p')}>Budget</SplitNavItem>
        <SplitNavItem navItem={{value:'D'}} toggleButton={toggle('drafts','d',{defaultChecked:true})}>Drafts</SplitNavItem>
        <SplitNavItem navItem={{value:'R'}} toggleButton={toggle('reports','r',{checked:false})}>Reports</SplitNavItem>
        <SplitNavItem navItem={{value:'C'}} toggleButton={toggle('calendar','c',{checked:calendar})}>Calendar</SplitNavItem>
        <NavItem value="S">Settings</NavItem>
      </Nav>
    </nav>
    <Button>After</Button>
    <span id="history">Requests {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
