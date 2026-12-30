import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,SpinButton,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.changes=[]
function Measurements(){
  const [value,setValue]=React.useState(3)
  const [display,setDisplay]=React.useState('3 kg')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:16,display:'flex',flexDirection:'column',gap:12}}>
      <SpinButton aria-label="Weight" value={value} displayValue={display} onChange={(_,data)=>{
        if(data.displayValue!==undefined){
          window.changes.push('T['+data.displayValue+']')
          setDisplay(data.displayValue)
        }
        if(data.value!==undefined){
          window.changes.push('N['+data.value+']')
          setValue(data.value)
          setDisplay(data.value+' kg')
        }
      }}/>
      <SpinButton aria-label="Fixed" value={8} displayValue="8 px" onChange={(_,data)=>{
        if(data.displayValue!==undefined)window.changes.push('F['+data.displayValue+']')
      }}/>
      <SpinButton aria-label="Local" defaultValue={6} displayValue="ignored" onChange={(_,data)=>{
        if(data.displayValue!==undefined)window.changes.push('L['+data.displayValue+']')
      }}/>
      <button>Done</button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Measurements/>)
