import React from 'react'
import {createRoot} from 'react-dom/client'
import {Field,Select,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.events=[]
function Options(){
  const [items,setItems]=React.useState([
    {value:'a',label:'Blue'}, {value:'b',label:'Green',disabled:true},
    {value:'c',label:'Red'}, {value:'d',label:'Gold'}
  ])
  const [value,setValue]=React.useState('a')
  const round=React.useRef(0)
  function replace(){
    const names={a:'Blue',b:'Green',c:'Crimson',d:'Gold',e:'Amber'}
    const values=['cba','cab','cb','bdc','bd','db','dc','ce'][round.current++ % 8]
    setItems([...values].map(value=>({value,label:names[value]})))
  }
  const choices=items.map(({value,label,disabled})=>
    <option key={value} value={value} disabled={disabled}>{label}</option>)
  function record(name,next){
    window.events.push([name,next])
    if(name==='Color') setValue(next)
  }
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,minHeight:360,boxSizing:'border-box'}}>
    <Field label="Color" hint="Choose one" validationMessage="Missing color" required>
      <Select value={value} onChange={(_,data)=>record('Color',data.value)}>{choices}</Select>
    </Field>
    <Select aria-label="Locked" disabled value="c">{choices}</Select>
    <Select aria-label="Rejected" value="a" onChange={(_,data)=>record('Rejected',data.value)}>{choices}</Select>
    <Select aria-label="Local" onChange={(_,data)=>record('Local',data.value)}>{choices}</Select>
    <button onClick={replace}>
      Replace
    </button>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<Options/>)
