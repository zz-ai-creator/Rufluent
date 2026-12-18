import React from 'react'
import {createRoot} from 'react-dom/client'
import {Field,RadioGroup,Radio,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
window.changes=[]
const root=createRoot(document.querySelector('main'))
window.showFields=()=>root.render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <Field label="Format*" required hint="Choose one" validationMessage="Missing format">
      <RadioGroup defaultValue="a" onChange={(_,d)=>window.changes.push(['group',d.value])}>
        <Radio label="Plain" value="a"/>
        <Radio label="Rich" value="b" onChange={(_,d)=>window.changes.push(['radio',d.value])}/>
      </RadioGroup>
    </Field>
    <RadioGroup aria-label="Locked" required disabled defaultValue="c">
      <Radio label="Fixed" value="c"/>
      <Radio label="Other" value="d"/>
          <Radio label="Override" value="g" disabled={false} required={false}/>
    </RadioGroup>
    <RadioGroup aria-label="Controlled" value="e" onChange={(_,d)=>window.changes.push(['request',d.value])}>
      <Radio label="Current" value="e"/>
      <Radio label="Rejected" value="f"/>
    </RadioGroup>
  </FluentProvider>)
root.render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:16,padding:16,minHeight:320,boxSizing:'border-box'}}>
    {['vertical','horizontal','horizontal-stacked'].map((layout,i)=>
      <RadioGroup key={layout} layout={layout} aria-label={layout} defaultValue="b"
        onChange={(_,data)=>window.changes.push([i,data.value])}>
        <Radio label={'One '+i} value="a"/>
        <Radio label={'Two '+i} value="b"/>
        <Radio label={'Off '+i} value="c" disabled/>
        <Radio label={'End '+i} value="d"/>
      </RadioGroup>)}
  </FluentProvider>)
