import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, Tag, TagPicker, TagPickerButton, TagPickerControl,
  TagPickerGroup, TagPickerInput, TagPickerList, TagPickerOption, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const sizes = ['medium', 'large', 'extra-large']
const appearances = ['outline', 'underline', 'filled-lighter', 'filled-darker']
const line = {display:'flex', gap:16}

function Page() {
  const [chosen, choose] = React.useState(false)
  const [button, switchMode] = React.useState(false)
  const values = chosen ? ['Ada','Ben'] : []
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div style={{...line, flexDirection:'column', padding:24, backgroundColor:window.dark?'#1f1f1f':'#f5f5f5'}}>
      <div style={line}>
        <Button onClick={()=>choose(!chosen)}>Toggle tags</Button>
        <Button onClick={()=>switchMode(!button)}>Switch editor</Button>
      </div>
      <div style={line}>
        {sizes.map(size=><div key={size} style={{...line, flexDirection:'column', width:284}}>
          {appearances.map(appearance=>{
            const name = size+' '+appearance
            return <TagPicker key={name} size={size} appearance={appearance} selectedOptions={values}>
              <TagPickerControl>
                <TagPickerGroup aria-label={'Chosen '+name}>
                  {values.map(v=><Tag key={v} value={v} dismissible>{v}</Tag>)}
                </TagPickerGroup>
                {button ? <TagPickerButton aria-label={name} placeholder={'Pick '+name}/>
                        : <TagPickerInput aria-label={name} placeholder="Add people"/>}
              </TagPickerControl>
              <TagPickerList><TagPickerOption value="Cleo">Cleo</TagPickerOption></TagPickerList>
            </TagPicker>
          })}
        </div>)}
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
