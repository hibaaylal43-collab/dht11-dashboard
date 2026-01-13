from django.contrib import admin
from .models import Dht11

@admin.register(Dht11)
class Dht11Admin(admin.ModelAdmin):
    list_display = ['id', 'temp', 'hum', 'dt']
    list_filter = ['dt']
    search_fields = ['temp', 'hum']
    ordering = ['-dt']
    from django.contrib import admin
    from .models import ThresholdConfig

    @admin.register(ThresholdConfig)
    class ThresholdConfigAdmin(admin.ModelAdmin):
        list_display = ("min_temp", "max_temp", "updated_at", "updated_by")
