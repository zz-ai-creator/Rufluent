import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Tooltip,webLightTheme,webDarkTheme} from '@fluentui/react-components'

createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{display:'flex',height:'100vh'}}>
    <div data-pane style={{width:360,overflow:'auto',scrollbarWidth:'none'}}>
      <FluentProvider dir="rtl" style={{display:'flex',flexDirection:'column',alignItems:'center',
          height:800,boxSizing:'border-box',paddingTop:200}}>
        <Tooltip withArrow content="مشاركة الملفات" appearance="inverted" relationship="description">
          <Button>Share</Button>
        </Tooltip>
      </FluentProvider>
    </div>
    <div style={{display:'flex',alignItems:'flex-start',paddingLeft:120,paddingTop:120}}>
      <Tooltip withArrow content="Save changes" positioning="after-top" relationship="description">
        <Button>Save</Button>
      </Tooltip>
    </div>
  </FluentProvider>
)
