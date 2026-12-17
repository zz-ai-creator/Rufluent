import React from 'react'
import {createRoot} from 'react-dom/client'
import {Divider,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
const rows=[
  {},
  {
    "inset": true,
    "appearance": "strong"
  },
  {
    "alignContent": "start",
    "appearance": "subtle",
    "children": "Start"
  },
  {
    "appearance": "brand",
    "children": "Center"
  },
  {
    "alignContent": "end",
    "appearance": "strong",
    "children": "End"
  },
  {
    "alignContent": "start",
    "inset": true,
    "children": "First"
  },
  {
    "inset": true,
    "appearance": "subtle",
    "children": "Middle"
  },
  {
    "alignContent": "end",
    "appearance": "brand",
    "inset": true,
    "children": "Last"
  }
]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    {rows.map(({children,...props},i)=><div key={i} style={{display:'flex',height:128}}>
      {[false,true].map(vertical=><div key={String(vertical)} style={{width:240,display:'flex'}}>
        <Divider {...props} vertical={vertical}>{children ? (vertical?'V ':'H ')+children : undefined}</Divider>
      </div>)}
    </div>)}
  </FluentProvider>)
