import React from 'react'
import {createRoot} from 'react-dom/client'
import {Tab, TabList, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

window.changes=[]
const groups=[
  {defaultSelectedValue:'one', selectTabOnFocus:true},
  {selectedValue:'one'},
  {disabled:true, defaultSelectedValue:'two'}
]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    {groups.map((props,i)=>
      <TabList key={i} aria-label={'Group '+i} {...props}
        onTabSelect={(_,data)=>window.changes.push([i,data.value])}>
        <Tab value="one">{'One '+i}</Tab>
        <Tab value="two">{'Two '+i}</Tab>
      </TabList>)}
    <button>After</button>
  </FluentProvider>)
