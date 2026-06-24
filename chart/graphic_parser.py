TRANSLATOR = {
    'extend': {
        'r': 'right',
        'l': 'left',
        'b': 'both',
        'n': 'none',
    },
    'yLoc': {
        'pr': 'price',
        'ab': 'abovebar',
        'bl': 'belowbar',
    },
    'labelStyle': {
        'n': 'none',
        'xcr': 'xcross',
        'cr': 'cross',
        'tup': 'triangleup',
        'tdn': 'triangledown',
        'flg': 'flag',
        'cir': 'circle',
        'aup': 'arrowup',
        'adn': 'arrowdown',
        'lup': 'label_up',
        'ldn': 'label_down',
        'llf': 'label_left',
        'lrg': 'label_right',
        'llwlf': 'label_lower_left',
        'llwrg': 'label_lower_right',
        'luplf': 'label_upper_left',
        'luprg': 'label_upper_right',
        'lcn': 'label_center',
        'sq': 'square',
        'dia': 'diamond',
    },
    'lineStyle': {
        'sol': 'solid',
        'dot': 'dotted',
        'dsh': 'dashed',
        'al': 'arrow_left',
        'ar': 'arrow_right',
        'ab': 'arrow_both',
    },
    'boxStyle': {
        'sol': 'solid',
        'dot': 'dotted',
        'dsh': 'dashed',
    },
}

def get_translated(category, key, default=None):
    if default is None:
        default = key
    return TRANSLATOR.get(category, {}).get(key, default)

def graphic_parse(raw_graphic=None, indexes=None):
    if raw_graphic is None:
        raw_graphic = {}
    if indexes is None:
        indexes = []

    labels = []
    for l in raw_graphic.get('dwglabels', {}).values():
        x_idx = l.get('x')
        x_val = indexes[x_idx] if (x_idx is not None and x_idx < len(indexes)) else x_idx
        labels.append({
            'id': l.get('id'),
            'x': x_val,
            'y': l.get('y'),
            'yLoc': get_translated('yLoc', l.get('yl')),
            'text': l.get('t'),
            'style': get_translated('labelStyle', l.get('st')),
            'color': l.get('ci'),
            'textColor': l.get('tci'),
            'size': l.get('sz'),
            'textAlign': l.get('ta'),
            'toolTip': l.get('tt'),
        })

    lines = []
    for l in raw_graphic.get('dwglines', {}).values():
        x1_idx = l.get('x1')
        x2_idx = l.get('x2')
        x1_val = indexes[x1_idx] if (x1_idx is not None and x1_idx < len(indexes)) else x1_idx
        x2_val = indexes[x2_idx] if (x2_idx is not None and x2_idx < len(indexes)) else x2_idx
        lines.append({
            'id': l.get('id'),
            'x1': x1_val,
            'y1': l.get('y1'),
            'x2': x2_val,
            'y2': l.get('y2'),
            'extend': get_translated('extend', l.get('ex')),
            'style': get_translated('lineStyle', l.get('st')),
            'color': l.get('ci'),
            'width': l.get('w'),
        })

    boxes = []
    for b in raw_graphic.get('dwgboxes', {}).values():
        x1_idx = b.get('x1')
        x2_idx = b.get('x2')
        x1_val = indexes[x1_idx] if (x1_idx is not None and x1_idx < len(indexes)) else x1_idx
        x2_val = indexes[x2_idx] if (x2_idx is not None and x2_idx < len(indexes)) else x2_idx
        boxes.append({
            'id': b.get('id'),
            'x1': x1_val,
            'y1': b.get('y1'),
            'x2': x2_val,
            'y2': b.get('y2'),
            'color': b.get('c'),
            'bgColor': b.get('bc'),
            'extend': get_translated('extend', b.get('ex')),
            'style': get_translated('boxStyle', b.get('st')),
            'width': b.get('w'),
            'text': b.get('t'),
            'textSize': b.get('ts'),
            'textColor': b.get('tc'),
            'textVAlign': b.get('tva'),
            'textHAlign': b.get('tha'),
            'textWrap': b.get('tw'),
        })

    tables = []
    for t in raw_graphic.get('dwgtables', {}).values():
        table_id = t.get('id')
        
        def get_cells(t_id=table_id):
            cells_by_pos = {}
            max_row = -1
            max_col = -1
            for cell in raw_graphic.get('dwgtablecells', {}).values():
                if cell.get('tid') != t_id:
                    continue
                r = cell.get('row', 0)
                c = cell.get('col', 0)
                cells_by_pos[(r, c)] = {
                    'id': cell.get('id'),
                    'text': cell.get('t'),
                    'width': cell.get('w'),
                    'height': cell.get('h'),
                    'textColor': cell.get('tc'),
                    'textHAlign': cell.get('tha'),
                    'textVAlign': cell.get('tva'),
                    'textSize': cell.get('ts'),
                    'bgColor': cell.get('bgc'),
                }
                max_row = max(max_row, r)
                max_col = max(max_col, c)

            matrix = []
            for r in range(max_row + 1):
                row_list = []
                for c in range(max_col + 1):
                    row_list.append(cells_by_pos.get((r, c)))
                matrix.append(row_list)
            return matrix

        tables.append({
            'id': table_id,
            'position': t.get('pos'),
            'rows': t.get('rows'),
            'columns': t.get('cols'),
            'bgColor': t.get('bgc'),
            'frameColor': t.get('frmc'),
            'frameWidth': t.get('frmw'),
            'borderColor': t.get('brdc'),
            'borderWidth': t.get('brdw'),
            'cells': get_cells
        })

    horiz_lines = []
    for h in raw_graphic.get('horizlines', {}).values():
        start_idx = h.get('startIndex')
        end_idx = h.get('endIndex')
        start_val = indexes[start_idx] if (start_idx is not None and start_idx < len(indexes)) else start_idx
        end_val = indexes[end_idx] if (end_idx is not None and end_idx < len(indexes)) else end_idx
        h_copy = dict(h)
        h_copy['startIndex'] = start_val
        h_copy['endIndex'] = end_val
        horiz_lines.append(h_copy)

    polygons = []
    for p in raw_graphic.get('polygons', {}).values():
        p_copy = dict(p)
        parsed_pts = []
        for pt in p.get('points', []):
            pt_copy = dict(pt)
            pt_idx = pt.get('index')
            pt_copy['index'] = indexes[pt_idx] if (pt_idx is not None and pt_idx < len(indexes)) else pt_idx
            parsed_pts.append(pt_copy)
        p_copy['points'] = parsed_pts
        polygons.append(p_copy)

    horiz_hists = []
    for h in raw_graphic.get('hhists', {}).values():
        h_copy = dict(h)
        first_idx = h.get('firstBarTime')
        last_idx = h.get('lastBarTime')
        h_copy['firstBarTime'] = indexes[first_idx] if (first_idx is not None and first_idx < len(indexes)) else first_idx
        h_copy['lastBarTime'] = indexes[last_idx] if (last_idx is not None and last_idx < len(indexes)) else last_idx
        horiz_hists.append(h_copy)

    return {
        'labels': labels,
        'lines': lines,
        'boxes': boxes,
        'tables': tables,
        'horizLines': horiz_lines,
        'polygons': polygons,
        'horizHists': horiz_hists,
        'raw': lambda: raw_graphic
    }
