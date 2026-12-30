import React from 'react'
import {createRoot} from 'react-dom/client'
import {Listbox,Option,OptionGroup,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Page(){
  const [log,add]=React.useReducer((s,x)=>s+'['+x.join('')+']','')
  const change=(_,data)=>add(data.selectedOptions)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'stretch',gap:16}}>
      <Button style={{alignSelf:'flex-start'}}>Before</Button>
      <Listbox aria-label="Colors" {...(window.controlled?{selectedOptions:['B']}:{defaultSelectedOptions:['B']})} onOptionSelect={change}>
        <OptionGroup label="Palette">
          <Option value="A">Amber</Option>
          <Option value="B">Blue</Option>
          <Option value="C" disabled>Coral</Option>
          <Option value="D">Denim</Option>
        </OptionGroup>
      </Listbox>
      <Listbox aria-label="Fruit" multiselect {...(window.controlled?{selectedOptions:['P']}:{defaultSelectedOptions:['P']})} onOptionSelect={change}>
        <Option value="M">Mango</Option>
        <Option value="P">Pear</Option>
        <Option value="L" disabled>Lemon</Option>
      </Listbox>
      <Button style={{alignSelf:'flex-start'}}>After</Button>
      <span id="log">History {log}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
