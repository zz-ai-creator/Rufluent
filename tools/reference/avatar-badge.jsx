import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',alignItems:'center',gap:16,padding:16,background:'#a8d7ef',height:160,boxSizing:'border-box'}}>
    <Avatar name="Ada" size={24} badge={{status:"available"}}/>
    <Avatar name="Ben" size={32} badge={{status:"busy"}}/>
    <Avatar name="Cora" size={40} badge={{status:"available"}} active="active" shape="square"/>
    <Avatar name="Dana" size={56} badge={{status:"away"}}/>
    <Avatar name="Eli" size={72} badge={{status:"available"}} active="active"/>
    <Avatar name="Fay" size={96} badge={{status:"busy"}}/>
  </FluentProvider>)
