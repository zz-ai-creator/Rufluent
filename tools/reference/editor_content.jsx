import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Input, SearchBox, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const custom = {
  spacingHorizontalXXS:'5px', spacingHorizontalXS:'7px', spacingHorizontalSNudge:'10px',
  spacingHorizontalS:'12px', spacingHorizontalMNudge:'14px', spacingHorizontalM:'18px',
}
const stack = {display:'flex',flexDirection:'column',gap:12}
function Column({size}) {
  return <div style={{...stack,width:264}}>
    {['plain','before','after','both','disabled','search','customSearch'].map(kind=>{
      const search = kind === 'search' || kind === 'customSearch'
      const Control = search ? SearchBox : Input
      const both = ['both','disabled','customSearch'].includes(kind)
      const label = size+'-'+kind
      return <div key={kind} role="group" aria-label={label} style={{display:'flex',flexDirection:'column'}}>
        <Control size={size} aria-label={label} defaultValue="125" disabled={kind==='disabled'}
          contentBefore={both || kind==='before' ? 'USD' : undefined}
          contentAfter={both || kind==='after' ? 'kg' : undefined}/>
      </div>
    })}
  </div>
}
function Page() {
  const [step,next] = React.useReducer(n=>(n+1)%4,0)
  const base = window.dark ? webDarkTheme : webLightTheme
  return <FluentProvider theme={step===1||step===2 ? {...base,...custom} : base} dir={step>=2?'rtl':'ltr'}
    style={{...stack,height:'100vh',padding:12,boxSizing:'border-box'}}>
    <div style={{display:'flex',gap:12}}>
      {['small','medium','large'].map(size=><Column key={size} size={size}/>)}
    </div>
    <button style={{width:96,height:32}} onClick={next}>Next</button>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
