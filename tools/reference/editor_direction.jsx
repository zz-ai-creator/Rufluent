import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, Combobox, Dropdown, FluentProvider, Label, Option, SearchBox, SpinButton, TagPicker,
  TagPickerControl, TagPickerGroup, TagPickerInput, TagPickerList, TagPickerOption,
  webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const sizes=['small','medium','large']
const stack={display:'flex',flexDirection:'column'}
function Editors(){
  return <div data-group="" style={{...stack,width:300,gap:14}}>
    {sizes.map(size=><Label key={size} size={size} required>Name</Label>)}
    {sizes.map(size=><SearchBox key={size} aria-label={'Files '+size} placeholder="Find files"
      root={{style:{width:'100%'}}} size={size}/>)}
    {sizes.map(size=><Combobox key={size} aria-label={'Color '+size} size={size} placeholder="Choose a color">
      <Option value="A">Amber</Option>
      <Option value="B">Blue</Option>
    </Combobox>)}
    {sizes.slice(0,2).map(size=><SpinButton key={size} aria-label={'Count '+size} size={size} defaultValue={25}/>)}
    {['medium','large','extra-large'].map(size=><TagPicker key={size} size={size}>
      <TagPickerControl>
        <TagPickerGroup aria-label={'Team '+size}/>
        <TagPickerInput aria-label={'Names '+size} placeholder="Add people"/>
      </TagPickerControl>
      <TagPickerList><TagPickerOption value="Cleo">Cleo</TagPickerOption></TagPickerList>
    </TagPicker>)}
    {sizes.map(size=><Dropdown key={size} aria-label={'Place '+size} size={size} placeholder="Choose a place">
      <Option value="A">Athens</Option>
    </Dropdown>)}
  </div>
}
function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Editors/>
      <div dir="ltr"><Editors/></div>
      <div dir="rtl"><Editors/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
