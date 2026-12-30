import React from 'react'
import {createRoot} from 'react-dom/client'
import {Combobox,Option,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Page(){
  const [log,append]=React.useReducer((s,x)=>s+x,'')
  const [auto,setAuto]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button onClick={()=>setAuto(!auto)}>Auto-focus {auto?'on':'off'}</Button>
      <Combobox freeform disableAutoFocus={!auto} aria-label="Colors" placeholder="Choose a color"
        onInput={e=>append('('+e.target.value+')')}
        onOpenChange={(_,d)=>append(d.open?'+':'-')}
        onOptionSelect={(_,d)=>append('['+d.selectedOptions.join('')+']')}>
        <Option value="A">Amber</Option>
        <Option value="B">Blue</Option>
        <Option value="C" disabled>Coral</Option>
        <Option value="D">Denim</Option>
      </Combobox>
      <Button>After</Button>
      <span id="log">History {log}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
