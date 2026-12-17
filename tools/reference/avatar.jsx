import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
const rows=[
  {
    "name": "Ada Lovelace",
    "size": 16,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 20,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 24,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 28,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 32,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 36,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 40,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 48,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 56,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 64,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 72,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 96,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 120,
    "shape": "square"
  },
  {
    "name": "Ada Lovelace",
    "size": 128,
    "shape": "square"
  },
  {
    "name": "Riley Morgan",
    "color": "neutral"
  },
  {
    "name": "Riley Morgan",
    "color": "brand"
  },
  {
    "name": "Riley Morgan",
    "color": "dark-red"
  },
  {
    "name": "Riley Morgan",
    "color": "cranberry"
  },
  {
    "name": "Riley Morgan",
    "color": "red"
  },
  {
    "name": "Riley Morgan",
    "color": "pumpkin"
  },
  {
    "name": "Riley Morgan",
    "color": "peach"
  },
  {
    "name": "Riley Morgan",
    "color": "marigold"
  },
  {
    "name": "Riley Morgan",
    "color": "gold"
  },
  {
    "name": "Riley Morgan",
    "color": "brass"
  },
  {
    "name": "Riley Morgan",
    "color": "brown"
  },
  {
    "name": "Riley Morgan",
    "color": "forest"
  },
  {
    "name": "Riley Morgan",
    "color": "seafoam"
  },
  {
    "name": "Riley Morgan",
    "color": "dark-green"
  },
  {
    "name": "Riley Morgan",
    "color": "light-teal"
  },
  {
    "name": "Riley Morgan",
    "color": "teal"
  },
  {
    "name": "Riley Morgan",
    "color": "steel"
  },
  {
    "name": "Riley Morgan",
    "color": "blue"
  },
  {
    "name": "Riley Morgan",
    "color": "royal-blue"
  },
  {
    "name": "Riley Morgan",
    "color": "cornflower"
  },
  {
    "name": "Riley Morgan",
    "color": "navy"
  },
  {
    "name": "Riley Morgan",
    "color": "lavender"
  },
  {
    "name": "Riley Morgan",
    "color": "purple"
  },
  {
    "name": "Riley Morgan",
    "color": "grape"
  },
  {
    "name": "Riley Morgan",
    "color": "lilac"
  },
  {
    "name": "Riley Morgan",
    "color": "pink"
  },
  {
    "name": "Riley Morgan",
    "color": "magenta"
  },
  {
    "name": "Riley Morgan",
    "color": "plum"
  },
  {
    "name": "Riley Morgan",
    "color": "beige"
  },
  {
    "name": "Riley Morgan",
    "color": "mink"
  },
  {
    "name": "Riley Morgan",
    "color": "platinum"
  },
  {
    "name": "Riley Morgan",
    "color": "anchor"
  },
  {
    "name": "Amelia Jean Fox (Team)",
    "color": "colorful"
  },
  {
    "name": "Sam Lee",
    "initials": "FX",
    "color": "colorful",
    "idForColor": "fixed"
  }
]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <div style={{display:'grid',gridTemplateColumns:'repeat(6,144px)'}}>
      {rows.map((props,index)=><div key={index} style={{height:144,display:'grid',placeItems:'center'}}><Avatar {...props}/></div>)}
    </div>
  </FluentProvider>
)
