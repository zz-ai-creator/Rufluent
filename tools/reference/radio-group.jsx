import React from 'react'
import {createRoot} from 'react-dom/client'
import {RadioGroup,Radio,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
window.changes=[]
createRoot(document.querySelector('main')).render(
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
