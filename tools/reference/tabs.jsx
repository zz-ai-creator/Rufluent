import React from 'react'
import {createRoot} from 'react-dom/client'
import {Tab,TabList,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
window.changes=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:16,padding:16,minHeight:360,boxSizing:'border-box'}}>
    {['medium','small','large','vertical'].map((variant,i)=>
      <TabList key={variant} vertical={variant==='vertical'} size={i===3?'medium':variant}
        aria-label={variant} defaultSelectedValue="home"
        onTabSelect={(_,data)=>window.changes.push([i,data.value])}>
        <Tab value="home">Home</Tab>
        <Tab value="files">Files</Tab>
        <Tab value="locked" disabled>Locked</Tab>
        <Tab value="help">Help</Tab>
      </TabList>)}
  </FluentProvider>)
