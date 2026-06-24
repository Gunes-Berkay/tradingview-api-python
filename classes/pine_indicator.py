class PineIndicator:
    def __init__(self, options_dict):
        self._options = options_dict
        self._type = 'Script@tv-scripting-101!'

    @property
    def pine_id(self):
        return self._options.get('pineId')

    @property
    def pineId(self):
        return self.pine_id

    @property
    def pine_version(self):
        return self._options.get('pineVersion')

    @property
    def pineVersion(self):
        return self.pine_version

    @property
    def description(self):
        return self._options.get('description')

    @property
    def short_description(self):
        return self._options.get('shortDescription')

    @property
    def shortDescription(self):
        return self.short_description

    @property
    def inputs(self):
        return self._options.get('inputs')

    @property
    def plots(self):
        return self._options.get('plots')

    @property
    def type(self):
        return self._type

    @property
    def script(self):
        return self._options.get('script')

    def set_type(self, indicator_type='Script@tv-scripting-101!'):
        """Set the indicator type"""
        self._type = indicator_type

    def set_option(self, key, value):
        """Set a Pine Indicator input option"""
        prop_i = ''
        inputs_dict = self._options.get('inputs', {})

        if f"in_{key}" in inputs_dict:
            prop_i = f"in_{key}"
        elif key in inputs_dict:
            prop_i = key
        else:
            for k, val in inputs_dict.items():
                if val.get('inline') == key or val.get('internalID') == key:
                    prop_i = k
                    break

        if prop_i and prop_i in inputs_dict:
            inp = inputs_dict[prop_i]
            inp_type = inp.get('type')

            types_map = {
                'bool': bool,
                'integer': (int, float),
                'float': (int, float),
                'text': str
            }

            expected = types_map.get(inp_type)
            if expected and not isinstance(value, expected):
                type_name = "Boolean" if inp_type == 'bool' else ("Number" if inp_type in ('integer', 'float') else "String")
                raise Exception(f"Input '{inp.get('name')}' ({prop_i}) must be a {type_name} !")

            if 'options' in inp and value not in inp['options']:
                raise Exception(f"Input '{inp.get('name')}' ({prop_i}) must be one of these values: {inp['options']}")

            inp['value'] = value
        else:
            raise Exception(f"Input '{key}' not found ({prop_i}).")
