import React from 'react';
import {createRoot,hydrateRoot} from 'react-dom/client';
import {createDOMRenderer} from '@fluentui/react-components';
import {ReferenceRoot,IdSamples} from './render-root.jsx';

export function hydrateReference(doc){
 const el=doc.getElementById('root');
 const renderer=createDOMRenderer(doc);
 const errors=[];
 const root=hydrateRoot(el,<ReferenceRoot renderer={renderer} targetDocument={doc} scope={el.dataset.scope} initialDark={el.dataset.dark==='true'}/>,
  {onRecoverableError:e=>errors.push(String(e))});
 return {root,renderer,errors};
}
if(document.getElementById('root')?.hasAttribute('data-scope'))window.reference=hydrateReference(document);
else {
 const root=createRoot(document.getElementById('root'));
 window.displayIds=props=>root.render(<IdSamples {...props}/>);
}
