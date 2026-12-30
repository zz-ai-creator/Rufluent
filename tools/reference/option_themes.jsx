import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Listbox, Option, OptionGroup, webLightTheme, webDarkTheme,
  teamsDarkTheme, teamsHighContrastTheme} from '@fluentui/react-components'

const base = window.dark ? webDarkTheme : webLightTheme
const custom = {
  colorBrandBackground:'#714cb6',
  colorCompoundBrandBackground:'#a64210',
  colorNeutralBackground1:'#fff8f0',
  colorNeutralBackground1Hover:'#ffe8d4',
  colorNeutralBackground1Pressed:'#ffcfac',
  colorNeutralForeground1:'#502800',
  colorNeutralForeground1Hover:'#963900',
  colorNeutralForeground1Pressed:'#821533',
  colorNeutralForeground3:'#724430',
  colorNeutralForegroundDisabled:'#976d60',
  colorNeutralForegroundInverted:'#ffffbf',
  colorNeutralStrokeAccessible:'#99590d',
  colorNeutralStroke2:'#c59666',
  colorStrokeFocus2:'#6429ce',
}

function Menu({name, multiple}) {
  return <Listbox style={{width:196}} aria-label={name} multiselect={multiple}
    defaultSelectedOptions={multiple ? ['A','B'] : ['A']}>
    <OptionGroup label="Today">
      <Option value="A">Planning</Option>
      <Option value="B" disabled>Review</Option>
    </OptionGroup>
    <Option value="C">Archive</Option>
  </Listbox>
}

function Page() {
  const [copper, change] = React.useState(true)
  return <FluentProvider theme={base}>
    <div style={{display:'flex', flexDirection:'column', padding:16, gap:16}}>
      <Button style={{alignSelf:'flex-start'}} onClick={() => change(!copper)}>Change palette</Button>
      <div style={{display:'flex', gap:16, alignItems:'flex-start',
        ...(copper && Object.fromEntries(Object.entries(custom).map(([k,v]) => ['--'+k,v])))}}>
        <Menu name="Single" multiple={false}/>
        <Menu name="Multiple" multiple/>
        <FluentProvider theme={copper ? teamsDarkTheme : teamsHighContrastTheme}>
          <Menu name="Nested" multiple/>
        </FluentProvider>
      </div>
    </div>
  </FluentProvider>
}

createRoot(document.querySelector('#app')).render(<Page/>)
