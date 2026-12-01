from django.contrib import admin
from .models import Membership, Song, Part, Revision, Approval, Comment, EditLock, Recording, AuditEvent
@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display=['user','interests','role','agreement_accepted_at']
    readonly_fields=['agreement_version','agreement_accepted_at']
    list_filter=['role']
    search_fields=['user__username','user__email']
    list_editable=['role']
# Workflow records are read-only: approvals and publication must use the normal gates.
class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self,request): return False
    def has_change_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return False
for model in (Song, Part, Revision, Approval, Comment, EditLock, Recording): admin.site.register(model,ReadOnlyAdmin)

@admin.register(AuditEvent)
class AuditEventAdmin(ReadOnlyAdmin):
    list_display = ['created', 'actor', 'action', 'song', 'scope', 'revision']
    list_filter = ['action', 'created']
    search_fields = ['actor__username', 'song__title']
    date_hierarchy = 'created'

admin.site.site_header='One Achord · Administration'
admin.site.site_title = 'One Achord admin'
