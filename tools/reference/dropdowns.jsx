import React from 'react'
import {createRoot} from 'react-dom/client'
import {Dropdown,Option,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Styles(){
  const variants=['outline','filled-lighter','filled-darker','underline','disabled']
    .flatMap(appearance=>['small','medium','large'].map(size=>({appearance,size})))
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',padding:24,gap:24}}>
      {[variants.slice(0,8),variants.slice(8)].map((column,i)=>
        <div key={i} style={{display:'flex',flexDirection:'column',gap:12}}>
          {column.map(({appearance,size})=>{
            const name=appearance+' '+size
            return <Dropdown key={name} size={size} appearance={appearance==='disabled'?'outline':appearance}
              aria-label={name} disabled={appearance==='disabled'} placeholder={name}>
              <Option value="A">Amber</Option>
            </Dropdown>
          })}
        </div>)}
    </div>
    <span id="log"/>
  </FluentProvider>
}

function Page(){
  const [log,append]=React.useReducer((s,x)=>s+x,'')
  const [keys,setKeys]=React.useState(['A'])
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button>Before</Button>
      <Dropdown aria-label="Colors" placeholder="Choose a color"
        {...(window.controlled?{selectedOptions:['A'],value:'Amber'}:window.selection?{selectedOptions:keys}:{})}
        onOpenChange={(_,d)=>append(d.open?'+':'-')}
        onOptionSelect={(_,d)=>{
          append('['+d.selectedOptions.join('')+']')
          if(window.selection && d.optionValue!=='D')setKeys(d.selectedOptions)
        }}>
        <Option value="A">Amber</Option>
        <Option value="B">Blue</Option>
        <Option value="C" disabled>Coral</Option>
        <Option value="D">Denim</Option>
      </Dropdown>
      <Button onClick={window.selection?()=>setKeys(['A']):undefined}>After</Button>
      <span id="log">History {log}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(window.styles?<Styles/>:<Page/>)
