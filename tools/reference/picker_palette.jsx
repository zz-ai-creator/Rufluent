import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, TagPicker, TagPickerButton, TagPickerControl, TagPickerGroup,
  TagPickerList, TagPickerOption, webLightTheme, webDarkTheme} from '@fluentui/react-components'

const palette = {
  '--colorNeutralBackground1': '#fff8f0',
  '--colorNeutralBackground1Hover': '#ffe8d4',
  '--colorNeutralBackground1Pressed': '#ffcfac',
  '--colorNeutralForeground1': '#502800',
  '--colorNeutralForeground1Hover': '#963900',
  '--colorNeutralForeground1Pressed': '#821533',
  '--colorStrokeFocus2': '#6429ce',
  '--spacingHorizontalXS': '8px',
  '--spacingHorizontalS': '12px',
  '--spacingVerticalSNudge': '8px',
  '--fontSizeBase300': '16px',
  '--lineHeightBase300': '22px',
  '--fontSizeBase200': '14px',
  '--lineHeightBase200': '18px',
}

function Page() {
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme} style={{padding:24}}>
    <TagPicker>
      <TagPickerControl>
        <TagPickerGroup aria-label="Selected"/>
        <TagPickerButton aria-label="People" placeholder="Choose people"/>
      </TagPickerControl>
      <TagPickerList style={palette}>
        <TagPickerOption value="Ada">Ada</TagPickerOption>
        <TagPickerOption value="Ben" disabled>Ben</TagPickerOption>
        <TagPickerOption value="Studio" text="Studio" media={<span>AB</span>}
          secondaryContent="Design team">Studio</TagPickerOption>
      </TagPickerList>
    </TagPicker>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
