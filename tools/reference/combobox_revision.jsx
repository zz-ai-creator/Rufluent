import React from 'react'
import {createRoot} from 'react-dom/client'
import {Combobox,Option,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Page(){
 const [revision,refresh]=React.useReducer(i=>i+1,0)
 const [disabled,disable]=React.useState(false)
 const [other,render]=React.useReducer(i=>i+1,0)
 const options=React.useMemo(()=>(<><Option value="A">Amber</Option>
        <Option value="B">Blue</Option>
        <Option value="C" disabled>Coral</Option>
        <Option value="D">Denim</Option>
      </>).props.children,[revision])
 function command(e) {
  if(!['1','2','3','4'].includes(e.key))return
  e.preventDefault();e.stopPropagation()
  if(e.key==='1')refresh()
  if(e.key==='2')disable(true)
  if(e.key==='3')disable(false)
  if(e.key==='4')render()
 }
  const [log,append]=React.useReducer((s,x)=>s+x,'')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div onKeyDownCapture={command} style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button>Before</Button>
      <Combobox disableAutoFocus={disabled} aria-label="Colors" placeholder="Choose a color"
        onInput={e=>append('('+e.target.value+')')}
        onOpenChange={(_,d)=>append(d.open?'+':'-')}
        onOptionSelect={(_,d)=>append('['+d.selectedOptions.join('')+']')}>
        {options}</Combobox>
      <Button>After</Button>
      <span id="log">History {log}.</span><span id="status">Status {revision}/{disabled?1:0}/{other}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
