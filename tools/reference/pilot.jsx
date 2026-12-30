import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, webLightTheme, webDarkTheme, Text, Button, Input} from '@fluentui/react-components'

const events = window.events = []
createRoot(document.body).render(
  <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:24,boxSizing:'border-box',height:'100vh'}}>
    <Text id="text">Account</Text>
    <Button id="button" onClick={()=>events.push('Save')}>Save</Button>
    <Input root={{id:'field',style:{width:240}}} aria-label="Name" placeholder="Name"
      onChange={(_,data)=>events.push(data.value)}/>
  </FluentProvider>
)
