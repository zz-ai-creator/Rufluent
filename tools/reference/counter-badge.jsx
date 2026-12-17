import React from 'react'
import {createRoot} from 'react-dom/client'
import {CounterBadge,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const icon=<span data-mark="" style={{width:8,height:8,background:'#a855f7'}}/>
const cases=[
  {},
  {
    "showZero": true
  },
  {
    "count": 7
  },
  {
    "count": 99
  },
  {
    "count": 100
  },
  {
    "count": 10,
    "overflowCount": 9,
    "color": "danger"
  },
  {
    "count": 8,
    "color": "important",
    "shape": "rounded"
  },
  {
    "count": 5,
    "color": "informative"
  },
  {
    "dot": true
  },
  {
    "count": 6,
    "dot": true,
    "color": "danger"
  },
  {
    "count": 4,
    "size": "tiny"
  },
  {
    "count": 3,
    "size": "extra-small"
  },
  {
    "count": 6,
    "size": "small",
    "shape": "rounded"
  },
  {
    "count": 42,
    "size": "large"
  },
  {
    "count": 54,
    "size": "extra-large"
  },
  {
    "count": 8,
    "appearance": "ghost"
  },
  {
    "count": 9,
    "appearance": "ghost",
    "color": "danger"
  },
  {
    "count": 101,
    "children": "New"
  },
  {
    "children": "Zero"
  },
  {
    "count": -1
  },
  { icon },
  { ...{"count":12}, icon },
  { ...{"count":13,"iconPosition":"after"}, icon },
  { ...{"count":14,"size":"extra-large"}, icon },
  { ...{"count":15,"size":"extra-large","iconPosition":"after"}, icon },
  { ...{"dot":true}, icon },
  { ...{"children":"Mail","color":"danger"}, icon },
  { ...{"count":0,"showZero":true,"size":"small","iconPosition":"after"}, icon }
]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    {cases.map((props,i)=><div key={i} data-case={i} style={{display:'flex',height:40,alignItems:'center',paddingLeft:16}}>
      <CounterBadge {...props}/>
    </div>)}
  </FluentProvider>)
