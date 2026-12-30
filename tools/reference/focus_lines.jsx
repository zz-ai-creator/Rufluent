import React from 'react'
import {createRoot} from 'react-dom/client'
import {Combobox, FluentProvider, Input, Option, SearchBox, Select, SpinButton,
  Textarea, webDarkTheme, webLightTheme} from '@fluentui/react-components'

function Editors() {
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
      style={{display:'flex', flexDirection:'column', padding:24, gap:20, minHeight:'100vh', boxSizing:'border-box'}}>
    <Input aria-label="Name"/>
    <SearchBox aria-label="Files"/>
    <SpinButton aria-label="Count" defaultValue={25}/>
    <Select aria-label="Format"><option value="a">Alpha</option></Select>
    <Combobox aria-label="Color"><Option value="a">Amber</Option></Combobox>
    <Textarea aria-label="Notes"/>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Editors/>)
