import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Accordion,AccordionHeader,AccordionItem,InfoButton,TagPicker,
  TagPickerButton,TagPickerControl,TagPickerGroup,TagPickerList,TagPickerOption,
  webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={
  colorNeutralForeground1:'#703160',
  colorNeutralForegroundDisabled:'#6e814b',
  colorNeutralStrokeAccessible:'#1c579e',
  colorNeutralForeground2BrandHover:'#a21c6f',
  colorNeutralForeground2BrandPressed:'#177d4b',
  colorNeutralForeground2BrandSelected:'#8d4f0f',
}
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,true)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...base,...colors}:base} style={{height:272,boxSizing:'border-box',
    display:'flex',flexDirection:'column',gap:16,padding:'16px 32px'}}>
    <button style={{width:112,height:32}} onClick={toggle}>Theme</button>
    <Accordion collapsible>
      <AccordionItem value="Inbox"><AccordionHeader>Inbox</AccordionHeader></AccordionItem>
      <AccordionItem value="Locked" disabled><AccordionHeader>Locked</AccordionHeader></AccordionItem>
    </Accordion>
    <div style={{display:'flex'}}><InfoButton aria-label="Details" info="Reports"/></div>
    <TagPicker>
      <TagPickerControl>
        <TagPickerGroup aria-label="Chosen"/>
        <TagPickerButton aria-label="People" placeholder="Invite"/>
      </TagPickerControl>
      <TagPickerList><TagPickerOption value="A">Amber</TagPickerOption></TagPickerList>
    </TagPicker>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
