import React from 'react';
import {renderToString,renderToStaticMarkup} from 'react-dom/server';
import {createDOMRenderer,renderToStyleElements} from '@fluentui/react-components';
import {ReferenceRoot} from './render-root.jsx';

export function renderReference(scope,initialDark){
 const renderer=createDOMRenderer();
 const content=renderToString(<ReferenceRoot renderer={renderer} scope={scope} initialDark={initialDark}/>);
 const css=renderToStaticMarkup(<>{renderToStyleElements(renderer)}</>);
 const root=renderToStaticMarkup(<div id="root" data-scope={scope} data-dark={String(initialDark)} dangerouslySetInnerHTML={{__html:content}}/>);
 return '<!doctype html><html lang="en"><meta charset="utf-8"><title>Rufluent · Workspace</title><style>body{margin:0}</style>'+css+'<body>'+root+'</body></html>';
}
