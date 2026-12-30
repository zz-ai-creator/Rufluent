import React from 'react'
import {createRoot} from 'react-dom/client'
import {PresenceBadge,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const statuses=['available','away','blocked','busy','do-not-disturb','offline','out-of-office','unknown']
const sizes=['tiny','extra-small','small','medium','large','extra-large']
const cell={display:'flex',alignItems:'center',justifyContent:'center',width:40,height:40}
const rowStyle={display:'flex',height:40}
function Demo(){
  const [away,setAway]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',padding:16,boxSizing:'border-box',height:'100vh'}}>
    {[false,true].map(oof=>sizes.map(size=>
      <div key={size+oof} style={rowStyle}>
        {statuses.map(status=><div style={cell} key={status}>
          <PresenceBadge size={size} status={status} outOfOffice={oof}/>
        </div>)}
      </div>))}
    <div style={rowStyle}>
      <div style={cell}><PresenceBadge/></div>
      <div style={cell}><PresenceBadge aria-label="Morgan" size={away?'extra-large':'small'}
        status={away?'away':'available'} outOfOffice={away}/></div>
      <div style={cell}><PresenceBadge aria-label="Custom" status="busy"
        icon={<svg width="16" height="16" viewBox="0 0 16 16"><path fill="currentColor" d="M2 2H14V14H2Z"/></svg>}/></div>
      <button style={{alignSelf:'center'}} onClick={()=>setAway(v=>!v)}>Change status</button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
