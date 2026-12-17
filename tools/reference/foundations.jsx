import React from 'react'
import {createRoot} from 'react-dom/client'
import {Text,Divider,Badge,Avatar,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
import {ChevronDownRegular} from '@fluentui/react-icons'

createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:12,padding:16,minHeight:360,boxSizing:'border-box'}}>
    <Text>Body</Text>
    <Text size={400} weight="semibold">Heading</Text>
    <ChevronDownRegular fontSize={20}/>
    <Divider/>
    <Badge>New</Badge>
    <Avatar name="Alex Morgan"/>
    <Avatar name="Alex Morgan" size={40} shape="square"/>
  </FluentProvider>)
