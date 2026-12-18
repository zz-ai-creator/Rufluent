import React from 'react'
import {createRoot} from 'react-dom/client'
import {Card,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.changes=[]
function Actions(){
  return <FluentProvider theme={webLightTheme}>
    <Card defaultSelected={false} checkbox={{'aria-label':'Select'}}
      onClick={e=>window.changes.push(['root',e.target.tagName])}
      onSelectionChange={(e,d)=>window.changes.push([e.type,d.selected])}>
      <button onClick={()=>window.changes.push(['child'])}>Action</button>
    </Card>
  </FluentProvider>
}
function Example(){
  const [selected,setSelected]=React.useState(false)
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',padding:16,gap:16,minHeight:'100vh',boxSizing:'border-box'}}>
    {['Local','Bound','Rejected','Locked'].map((name,i)=>
      <Card key={name} checkbox={{'aria-label':name}} disabled={i===3}
        {...(i===0||i===3?{defaultSelected:true}:{selected:i===1?selected:false})}
        onSelectionChange={(_,next)=>{
          window.changes.push([name,next.selected])
          if(i===1)setSelected(next.selected)
        }}>
        <span>{name}</span>
      </Card>)}
    <button>After</button>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(window.probe?<Actions/>:<Example/>)
