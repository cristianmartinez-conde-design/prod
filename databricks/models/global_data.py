class GlobalData:
    
    def __init__(self, df=None, start_date=None, end_date=None, kpi=None, proceso=None, 
                 sub_proceso=None, item=None, sub_item=None, nivel=None, grupo=None):
        
        self._df = df
        self._start_date = start_date
        self._end_date = end_date
        self._kpi = kpi
        self._proceso = proceso
        self._sub_proceso = sub_proceso
        self._item = item
        self._sub_item = sub_item
        self._nivel = nivel
        self._grupo = grupo

    # Getter
    @property
    def df(self):
        return self._df

    # Setter
    @df.setter
    def df(self, df):
        self._df = df

    @property
    def start_date(self):
        return self._start_date

    @start_date.setter
    def start_date(self, start_date):
        self._start_date = start_date

    @property
    def end_date(self):
        return self._end_date

    @end_date.setter
    def end_date(self, end_date):
        self._end_date = end_date

    @property
    def kpi(self):
        return self._kpi

    @kpi.setter
    def kpi(self, kpi):
        self._kpi = kpi

    @property
    def proceso(self):
        return self._proceso

    @proceso.setter
    def proceso(self, proceso):
        self._proceso = proceso

    @property
    def sub_proceso(self):
        return self._sub_proceso

    @sub_proceso.setter
    def sub_proceso(self, sub_proceso):
        self._sub_proceso = sub_proceso

    @property
    def item(self):
        return self._item

    @item.setter
    def item(self, item):
        self._item = item

    @property
    def sub_item(self):
        return self._sub_item

    @sub_item.setter
    def sub_item(self, sub_item):
        self._sub_item = sub_item

    @property
    def nivel(self):
        return self._nivel

    @nivel.setter
    def nivel(self, nivel):
        self._nivel = nivel

    @property
    def grupo(self):
        return self._grupo

    @grupo.setter
    def grupo(self, grupo):
        self._grupo = grupo
