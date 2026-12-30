import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,ComboboxProvider,ListboxProvider,Option} from '@fluentui/react-components'
import {ComboboxContext} from './node_modules/@fluentui/react-combobox/lib/contexts/ComboboxContext.js'
import {useContextSelector} from '@fluentui/react-context-selector'

function Legacy(){
  const open=useContextSelector(ComboboxContext,c=>c.open)
  const size=useContextSelector(ComboboxContext,c=>c.size)
  return <Button>{size+(open?' open':' closed')}</Button>
}
function Page(){
  const [multi,toggle]=React.useReducer(v=>!v,false)
  const [selectedOptions,set]=React.useState(['A'])
  const context={multiselect:multi,selectedOptions,registerOption:()=>()=>{},onOptionClick:()=>{},
    selectOption:(_,o)=>set(values=>multi?(values.includes(o.value)?values.filter(v=>v!==o.value):[...values,o.value]):[o.value])}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="host" style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={toggle}>Toggle selection</Button>
      <ComboboxProvider value={{open:multi,size:multi?'small':'medium'}}>
        <div aria-label="Colors" role={multi?'menu':'listbox'} style={{width:240}}>
          <ListboxProvider value={context}>
            <Option value="A">Amber</Option>
            <Option value="B">Blue</Option>
            <Option value="C" disabled>Coral</Option>
          </ListboxProvider>
        </div>
        <Legacy/>
      </ComboboxProvider>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
