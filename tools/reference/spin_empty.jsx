import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,SpinButton,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.changes=[]
function App(){
  const [n,setN]=React.useState(null)
  const changed=(name,accept)=>function(_,data){
    const {value,displayValue}=data
    window.changes.push([name,value??null,displayValue??null])
    if(accept && value!==undefined)setN(value)
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
      <SpinButton aria-label="Amount" value={n} min={3} max={7} onChange={changed('A',true)}/>
      <SpinButton aria-label="Pending" value={null} displayValue="Pending" min={3} max={7} onChange={changed('P')}/>
      <SpinButton aria-label="Local" defaultValue={null} min={3} max={7} onChange={changed('L')}/>
      <SpinButton aria-label="Free" defaultValue={null} step={0.25} onChange={changed('F')}/>
      <button onClick={()=>setN(null)}>Reset</button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
