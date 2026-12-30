import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Tag,TagGroup,
  InteractionTag,InteractionTagPrimary,InteractionTagSecondary} from '@fluentui/react-components'

function Demo(){
  const [history,add]=React.useReducer((s,e)=>s+e,'')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <button>Before</button>
    <TagGroup aria-label="Actions" onDismiss={(_,d)=>add('-'+d.value)} onTagSelect={(_,d)=>add('+'+d.value)}>
      <Tag value="A" dismissible>Alpha</Tag>
      <InteractionTag value="B">
        <InteractionTagPrimary hasSecondaryAction>Ben</InteractionTagPrimary>
        <InteractionTagSecondary disabled aria-label="Remove"/>
      </InteractionTag>
      <InteractionTag value="C">
        <InteractionTagPrimary disabled hasSecondaryAction>Cleo</InteractionTagPrimary>
        <InteractionTagSecondary aria-label="Remove"/>
      </InteractionTag>
    </TagGroup>
    <button>After</button>
    <div id="log">History {history}.</div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
