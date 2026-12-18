import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',alignItems:'center',gap:40,padding:32,height:160,boxSizing:'border-box'}}>
    <Avatar name="Ada" size={24} active="active"/>
    <Avatar name="Ben" size={32} active="inactive"/>
    <Avatar name="Cora" size={48} active="active" shape="square" color="red"/>
    <Avatar name="Dana" size={56} active="active" activeAppearance="shadow"/>
    <Avatar name="Eli" size={72} active="active" activeAppearance="ring-shadow"/>
  </FluentProvider>)
