import React from 'react'
import {createRoot} from 'react-dom/client'
import {Combobox,Option,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const options = <>
  <Option value="A">Amber</Option>
  <Option value="B">Blue</Option>
  <Option value="C" disabled>Coral</Option>
  <Option value="D">Denim</Option>
</>

function Page() {
  const [log,append]=React.useReducer((s,item)=>s+item,'')
  const [picked,setPicked]=React.useState(['D'])
  const events = {
    multiselect:true, placeholder:'Colors', expandIcon:{tabIndex:0},
    onInput:e=>append('('+e.target.value+')'),
    onOpenChange:(_,d)=>append(d.open?'+':'-'),
    onOptionSelect:(_,d)=>append(d.optionValue+'['+d.selectedOptions.join('')+']')
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'flex-start',padding:24,gap:8}}>
      <div style={{display:'flex',height:200,columnGap:24,alignItems:'flex-start'}}>
        <Combobox {...events} aria-label="Local" defaultSelectedOptions={['B']}>{options}</Combobox>
        <Combobox {...events} aria-label="Accept" selectedOptions={picked}
          onOptionSelect={(e,d)=>{setPicked(d.selectedOptions);events.onOptionSelect(e,d)}}>{options}</Combobox>
        <Combobox {...events} aria-label="Refuse" selectedOptions={['B']} freeform disableAutoFocus>{options}</Combobox>
      </div>
      <Button>After</Button>
      <span id="log">History {log}. Model {picked.join('')}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
