import React from 'react'
import {createRoot} from 'react-dom/client'
import {Badge,Button,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const stack={display:'flex',flexDirection:'column',gap:16}
const row={display:'flex',alignItems:'center',gap:16}
const icon=<span aria-hidden="true" style={{display:'block',width:'1em',height:'1em',background:'currentColor'}}/>

function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,padding:16,boxSizing:'border-box',height:'100vh'}}>
    <div style={row}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={stack}>
      {[undefined,'ltr','rtl'].map((dir,col)=>{
        const prefix='ABC'[col]
        return <div key={prefix} dir={dir} style={{...stack,gap:10}}>
          {['small','medium','large','extra-large'].map((size,index)=>
            <div key={size} style={row}>
              <Badge size={size} icon={icon}>{prefix+(index+1)}</Badge>
              <Badge size={size} icon={icon} iconPosition="after" appearance="outline">{prefix+(index+5)}</Badge>
              <Badge size={size} icon={icon}/>
            </div>)}
          <div style={row}><Badge size="tiny" icon={icon}/><Badge size="extra-small" icon={icon}/></div>
        </div>
      })}
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
