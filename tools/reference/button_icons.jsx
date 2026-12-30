import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,ToggleButton,CompoundButton,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.events=[]
const names=['Add','Remove','Refresh','Back','Forward','Zoom','Pin','Follow','Star','Sort','Print','Share','Edit','Keep','Locked']
const glyph=<svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true"><path fill="currentColor" d="M4 4H16V16H4Z"/></svg>
const controls=[Button,Button,ToggleButton,CompoundButton,Button]
const appearances=['secondary','primary','subtle','outline','transparent']
const sizes=['small','medium','large']
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:16,padding:16}}>
    {controls.map((Control,row)=><div key={row} style={{display:'flex',alignItems:'center',gap:16}}>
      {sizes.map((size,col)=>{
        const i=row*3+col, name=names[i]
        const text=row===1||i===12||i===13
        const Component=i===13?ToggleButton:Control
        return <Component key={name} size={size} icon={glyph} aria-label={text?undefined:name}
          appearance={appearances[row]} iconPosition={col===1?'after':'before'}
          disabled={i===14} onClick={()=>window.events.push(i)}>{text?name:undefined}</Component>
      })}
    </div>)}
  </FluentProvider>)
