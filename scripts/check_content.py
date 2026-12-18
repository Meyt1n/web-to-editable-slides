"""Compare native table cells and chart display caches with the approved scene."""
import math
from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE


def normalize(text):
    return text.replace('\r\n', '\n').replace('\v', '\n')


def chart_points(series, field):
    # Preserve point indices. Missing or extra values must never shift later rows.
    result = {}
    for point in series._ser.xpath(f'./c:{field}//c:pt'):
        idx = int(point.get('idx'))
        values = point.xpath('./c:v')
        if idx in result or not values:
            raise ValueError('Invalid chart cache')
        result[idx] = values[0].text or ''
    return result


def chart_errors(element, chart):
    errors = []
    source = element['data']
    expected = element['series']
    kind = expected[0]['type']
    types = {'bar': XL_CHART_TYPE.COLUMN_CLUSTERED, 'line': XL_CHART_TYPE.LINE,
             'scatter': XL_CHART_TYPE.XY_SCATTER}
    if chart.chart_type != types[kind]:
        return ['chart type differs']
    if len(chart.series) != len(expected):
        return ['chart series count differs']
    for i, (spec, series) in enumerate(zip(expected, chart.series), 1):
        name = spec.get('name', spec['encode']['y'])
        if name != series.name:
            errors.append(f'series {i} expected {name!r}, got {series.name!r}')
        for axis, tag in zip('xy', ('xVal', 'yVal') if kind == 'scatter' else ('cat', 'val')):
            index = source['cols'].index(spec['encode'][axis])
            points = chart_points(series, tag)
            if set(points) != set(range(len(source['rows']))):
                errors.append(f'series {i} {axis} point count or indices differ')
                continue
            for j, row in enumerate(source['rows']):
                wanted, actual = row[index], points[j]
                if tag == 'cat':
                    equal = str(wanted) == actual
                else:
                    try:
                        equal = math.isclose(float(wanted), float(actual), rel_tol=1e-12)
                    except ValueError:
                        equal = False
                if not equal:
                    errors.append(f'series {i} {axis} row {j+1} expected {wanted!r}, got {actual!r}')
    return errors


def table_errors(element, table):
    rows = element['rows']
    if len(rows) != len(table.rows) or len(rows[0]) != len(table.columns):
        return ['table dimensions differ']
    errors = []
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            wanted = normalize(cell.get('text', ''))
            actual = normalize(table.cell(r, c).text)
            if wanted != actual:
                errors.append(f'R{r+1}C{c+1} expected {wanted!r}, got {actual!r}')
    return errors


def content_errors(scene, pptx):
    slides = Presentation(pptx).slides
    if len(slides) != len(scene['pages']):
        return ['Actual PPTX slide count differs from scene']
    errors = []
    for page, slide in zip(scene['pages'], slides):
        for element in page['elements']:
            kind = element['elementType']
            if kind not in ('table', 'chart'):
                continue
            name = element['elementId']
            matches = [s for s in slide.shapes if s.name == name]
            prefix = f"Page {page['id']}: {name}: "
            if len(matches) != 1 or not getattr(matches[0], 'has_' + kind):
                errors.append(prefix + f'expected a unique {kind}')
                continue
            shape = matches[0]
            messages = (table_errors(element, shape.table) if kind == 'table'
                        else chart_errors(element, shape.chart))
            errors.extend(prefix + m for m in messages)
    return errors
