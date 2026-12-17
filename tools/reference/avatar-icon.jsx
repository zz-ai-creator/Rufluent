import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
const rows=[
  {
    "name": "123 456",
    "size": 16,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 20,
    "shape": "square",
    "color": "brand"
  },
  {
    "name": "123 456",
    "size": 24,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 28,
    "shape": "square",
    "color": "brand"
  },
  {
    "name": "123 456",
    "size": 32,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 36,
    "shape": "square",
    "color": "brand"
  },
  {
    "name": "123 456",
    "size": 40,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 48,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 56,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 64,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 72,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 96,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 120,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": "123 456",
    "size": 128,
    "shape": "circular",
    "color": "neutral"
  },
  {
    "name": ""
  },
  {
    "name": "\u5f20\u4e09"
  },
  {
    "name": "\u0645\u062d\u0645\u062f"
  },
  {
    "name": "(Team)"
  }
]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <div style={{display:'grid',gridTemplateColumns:'repeat(6,144px)'}}>
      {rows.map((props,index)=><div key={index} style={{height:144,display:'grid',placeItems:'center'}}><Avatar {...props}/></div>)}
    </div>
  </FluentProvider>
)
