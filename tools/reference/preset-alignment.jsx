import React from 'react'
import {createRoot} from 'react-dom/client'
import * as Fluent from '@fluentui/react-components'

const {scheme,name,narrow}=window.fixture
const Sample=Fluent[name]
createRoot(document.querySelector('main')).render(
  <Fluent.FluentProvider theme={scheme==='dark'?Fluent.webDarkTheme:Fluent.webLightTheme} style={{minHeight:'100vh'}}>
    <div style={{width:narrow,display:'flex',flexDirection:'column'}}>
      <Sample>Alpha Alpha</Sample>
      <Sample wrap={false}>Alpha Alpha</Sample>
    </div>
    <div dir="rtl"><Sample block>Alpha</Sample><Sample block align="end">Alpha</Sample></div>
    <div style={{textAlign:'center'}}><Sample block>Alpha</Sample></div>
    <Sample block align="center">Alpha</Sample>
    <Sample block align="end">Alpha</Sample>
  </Fluent.FluentProvider>)
