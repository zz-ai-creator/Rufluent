import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
import {ChevronDownRegular} from '@fluentui/react-icons'

createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',alignItems:'start',gap:12,padding:16,minHeight:96,boxSizing:'border-box'}}>
    <ChevronDownRegular fontSize={16}/>
    <ChevronDownRegular title="More" fontSize={20}/>
    <ChevronDownRegular aria-label="Expand" fontSize={24} primaryFill="#0f6cbd"/>
    <ChevronDownRegular fontSize={32}/>
  </FluentProvider>)
