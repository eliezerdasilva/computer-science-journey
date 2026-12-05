#include "sysmonitor.h"
#include <gtk/gtk.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    GtkWidget *window, *cpu_value, *cpu_detail, *mem_value, *mem_detail;
    GtkWidget *swap_value, *swap_detail, *uptime_value, *host_value, *network_value, *temperature_value;
    GtkWidget *process_list, *storage_list;
    GtkWidget *cpu_chart, *memory_chart;
    SmSnapshot current, previous;
    gboolean have_previous;
    gboolean collecting;
    double cpu_history[120], mem_history[120];
    unsigned history_pos, history_count;
    gint64 last_update_us;
} AppState;

static void add_css(void) {
    GtkCssProvider *p=gtk_css_provider_new();
    gtk_css_provider_load_from_data(p,
        "window { background: #10151f; color: #e6edf7; }"
        ".title { font-size: 23px; font-weight: 700; color: #f4f7fb; }"
        ".muted { color: #9aa8bd; }"
        ".card { background: #192333; border: 1px solid #2a3a50; border-radius: 12px; padding: 14px; }"
        ".metric { font-size: 27px; font-weight: 700; color: #75b7ff; }"
        ".section { font-size: 15px; font-weight: 700; color: #dce8f8; }"
        "progressbar trough { background: #273449; border-radius: 8px; min-height: 8px; }"
        "progressbar progress { background: #55a7f5; border-radius: 8px; }"
        "list { background: transparent; } row { background: transparent; color: #dce8f8; }",
        -1);
    gtk_style_context_add_provider_for_display(gdk_display_get_default(),GTK_STYLE_PROVIDER(p),GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    g_object_unref(p);
}
static GtkWidget *label(const char *s,const char *cls) {
    GtkWidget *w=gtk_label_new(s); gtk_label_set_xalign(GTK_LABEL(w),0);
    if(cls) gtk_widget_add_css_class(w,cls); return w;
}
static GtkWidget *card(const char *title,GtkWidget **value,GtkWidget **detail) {
    GtkWidget *box=gtk_box_new(GTK_ORIENTATION_VERTICAL,7); gtk_widget_add_css_class(box,"card");
    gtk_box_append(GTK_BOX(box),label(title,"muted"));
    *value=label("—","metric"); gtk_box_append(GTK_BOX(box),*value);
    *detail=label("Aguardando dados","muted"); gtk_box_append(GTK_BOX(box),*detail);
    return box;
}
static void draw_chart(GtkDrawingArea *area,cairo_t *cr,int width,int height,gpointer data) {
    AppState *a=data; gboolean cpu=(area==GTK_DRAWING_AREA(a->cpu_chart));
    double *values=cpu?a->cpu_history:a->mem_history;
    cairo_set_source_rgb(cr,0.10,0.14,0.20); cairo_paint(cr);
    cairo_set_line_width(cr,1); cairo_set_source_rgba(cr,0.65,0.75,0.88,0.16);
    for(int i=1;i<4;i++){double y=height*i/4.0;cairo_move_to(cr,0,y);cairo_line_to(cr,width,y);} cairo_stroke(cr);
    if(a->history_count<2) return;
    cairo_set_line_width(cr,2.2); cairo_set_source_rgb(cr,cpu?0.30:0.20,cpu?0.68:0.78,cpu?0.98:0.48);
    for(unsigned i=0;i<a->history_count;i++){
        unsigned idx=(a->history_pos+120-a->history_count+i)%120;
        double x=(double)i/(a->history_count-1)*width;
        double y=height-(values[idx]/100.0)*height;
        if(i==0)cairo_move_to(cr,x,y);else cairo_line_to(cr,x,y);
    }
    cairo_stroke(cr);
}
static void refresh_processes(AppState *a) {
    GtkWidget *child; while((child=gtk_widget_get_first_child(a->process_list))) gtk_list_box_remove(GTK_LIST_BOX(a->process_list),child);
    for(size_t i=0;i<a->current.process_count;i++){
        SmProcess *p=&a->current.processes[i]; char text[256];
        snprintf(text,sizeof(text),"%-7d  %-24.24s  Estado: %c    RAM: %llu MB",p->pid,p->name,p->state?p->state:'?',(unsigned long long)(p->vm_rss_kb/1024));
        gtk_list_box_append(GTK_LIST_BOX(a->process_list),label(text,NULL));
    }
}
static void refresh_storage(AppState *a) {
    GtkWidget *child; while((child=gtk_widget_get_first_child(a->storage_list))) gtk_list_box_remove(GTK_LIST_BOX(a->storage_list),child);
    for(size_t i=0;i<a->current.storage_count;i++){
        SmStorage *s=&a->current.storage[i]; char text[384];
        snprintf(text,sizeof(text),"%s  —  %.1f / %.1f GB (%.0f%%)",s->mountpoint,s->used_bytes/1073741824.0,s->total_bytes/1073741824.0,s->used_percent);
        gtk_list_box_append(GTK_LIST_BOX(a->storage_list),label(text,NULL));
    }
}
typedef struct {
    SmSnapshot previous;
    gboolean have_previous;
    uint64_t elapsed_ms;
} CollectRequest;

static void collect_worker(GTask *task, gpointer source_object, gpointer task_data, GCancellable *cancellable) {
    (void)source_object; (void)cancellable;
    CollectRequest *request=task_data;
    SmSnapshot *snapshot=g_new0(SmSnapshot,1);
    int rc=sm_collect_snapshot(snapshot,request->have_previous?&request->previous:NULL,request->elapsed_ms);
    if(rc!=0) {
        g_free(snapshot);
        g_task_return_new_error(task,G_IO_ERROR,G_IO_ERROR_FAILED,"Falha ao coletar métricas do sistema (%d)",rc);
        return;
    }
    g_task_return_pointer(task,snapshot,g_free);
}

static void apply_snapshot(AppState *a, const SmSnapshot *snapshot) {
    a->current=*snapshot;
    char text[256];
    snprintf(text,sizeof(text),"%.0f%%",snapshot->cpu.usage_percent); gtk_label_set_text(GTK_LABEL(a->cpu_value),text);
    GString *cpuinfo=g_string_new(NULL);
    g_string_append_printf(cpuinfo,"%u CPUs lógicas • %s • ",snapshot->cpu.logical_cpus,snapshot->cpu.model[0]?snapshot->cpu.model:"Modelo indisponível");
    for(unsigned i=0;i<snapshot->cpu.core_count && i<8;i++) g_string_append_printf(cpuinfo,"CPU%u %.0f%%  ",i,snapshot->cpu.core_percent[i]);
    gtk_label_set_text(GTK_LABEL(a->cpu_detail),cpuinfo->str); g_string_free(cpuinfo,TRUE);
    snprintf(text,sizeof(text),"%.1f%%",snapshot->memory.used_percent); gtk_label_set_text(GTK_LABEL(a->mem_value),text);
    snprintf(text,sizeof(text),"%.2f / %.2f GB usados  •  disponível %.2f GB",snapshot->memory.used_kb/1048576.0,snapshot->memory.total_kb/1048576.0,snapshot->memory.available_kb/1048576.0); gtk_label_set_text(GTK_LABEL(a->mem_detail),text);
    uint64_t swap_used=snapshot->memory.swap_total_kb >= snapshot->memory.swap_free_kb ? snapshot->memory.swap_total_kb-snapshot->memory.swap_free_kb : 0;
    snprintf(text,sizeof(text),"%.1f%%  •  %.2f / %.2f GB",snapshot->memory.swap_used_percent,swap_used/1048576.0,snapshot->memory.swap_total_kb/1048576.0); gtk_label_set_text(GTK_LABEL(a->swap_value),text);
    gtk_label_set_text(GTK_LABEL(a->swap_detail),"Memória de troca utilizada");
    snprintf(text,sizeof(text),"%u dias, %02u:%02u:%02u",snapshot->uptime.days,snapshot->uptime.hours,snapshot->uptime.minutes,snapshot->uptime.secs); gtk_label_set_text(GTK_LABEL(a->uptime_value),text);
    snprintf(text,sizeof(text),"%s  •  %s",snapshot->hostname,snapshot->kernel); gtk_label_set_text(GTK_LABEL(a->host_value),text);
    if(snapshot->temperature_available) snprintf(text,sizeof(text),"Temperatura: %.1f °C",snapshot->temperature_c); else snprintf(text,sizeof(text),"Temperatura: sensor não disponível");
    gtk_label_set_text(GTK_LABEL(a->temperature_value),text);
    GString *net=g_string_new(NULL);
    for(size_t i=0;i<snapshot->network_count;i++) g_string_append_printf(net,"%s: ↓ %.1f KB/s  ↑ %.1f KB/s    ",snapshot->network[i].name,snapshot->network[i].rx_kbps,snapshot->network[i].tx_kbps);
    gtk_label_set_text(GTK_LABEL(a->network_value),net->len?net->str:"Nenhuma interface de rede encontrada"); g_string_free(net,TRUE);
    a->cpu_history[a->history_pos]=snapshot->cpu.usage_percent;
    a->mem_history[a->history_pos]=snapshot->memory.used_percent;
    a->history_pos=(a->history_pos+1)%120; if(a->history_count<120)a->history_count++;
    gtk_widget_queue_draw(a->cpu_chart); gtk_widget_queue_draw(a->memory_chart);
    refresh_processes(a); refresh_storage(a);
    a->previous=*snapshot; a->have_previous=TRUE;
}

static void collect_done(GObject *source, GAsyncResult *result, gpointer user_data) {
    (void)source;
    AppState *a=user_data;
    a->collecting=FALSE;
    GError *error=NULL;
    SmSnapshot *snapshot=g_task_propagate_pointer(G_TASK(result),&error);
    if(snapshot) { apply_snapshot(a,snapshot); g_free(snapshot); }
    else if(error) { g_warning("SysMonitor: %s",error->message); g_error_free(error); }
}

static gboolean update_ui(gpointer data) {
    AppState *a=data;
    if(a->collecting) return G_SOURCE_CONTINUE;
    gint64 now=g_get_monotonic_time();
    uint64_t elapsed=a->last_update_us?(uint64_t)((now-a->last_update_us)/1000):1000;
    if(elapsed==0) elapsed=1000;
    CollectRequest *request=g_new0(CollectRequest,1);
    request->have_previous=a->have_previous;
    if(a->have_previous) request->previous=a->previous;
    request->elapsed_ms=elapsed;
    a->last_update_us=now;
    a->collecting=TRUE;
    GTask *task=g_task_new(NULL,NULL,collect_done,a);
    g_task_set_task_data(task,request,g_free);
    g_task_run_in_thread(task,collect_worker);
    g_object_unref(task);
    return G_SOURCE_CONTINUE;
}
static GtkWidget *section(const char *title) {
    GtkWidget *l=label(title,"section"); gtk_widget_set_margin_top(l,8); return l;
}
static GtkWidget *chart_card(const char *title,GtkWidget **area,AppState *a,gboolean cpu) {
    GtkWidget *box=gtk_box_new(GTK_ORIENTATION_VERTICAL,8); gtk_widget_add_css_class(box,"card");
    gtk_box_append(GTK_BOX(box),label(title,"section"));
    *area=gtk_drawing_area_new(); gtk_drawing_area_set_content_height(GTK_DRAWING_AREA(*area),125); gtk_widget_set_hexpand(*area,TRUE);
    gtk_drawing_area_set_draw_func(GTK_DRAWING_AREA(*area),draw_chart,a,NULL); gtk_box_append(GTK_BOX(box),*area);
    return box;
}
static void activate(GtkApplication *app,gpointer data) {
    AppState *a=data; add_css();
    a->window=gtk_application_window_new(app); gtk_window_set_title(GTK_WINDOW(a->window),"SysMonitor — Linux System Monitor"); gtk_window_set_default_size(GTK_WINDOW(a->window),1120,780);
    GtkWidget *scroll=gtk_scrolled_window_new(); gtk_window_set_child(GTK_WINDOW(a->window),scroll);
    GtkWidget *root=gtk_box_new(GTK_ORIENTATION_VERTICAL,14); gtk_widget_set_margin_top(root,20);gtk_widget_set_margin_bottom(root,20);gtk_widget_set_margin_start(root,22);gtk_widget_set_margin_end(root,22);gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll),root);
    GtkWidget *header=gtk_box_new(GTK_ORIENTATION_HORIZONTAL,8); gtk_box_append(GTK_BOX(header),label("SysMonitor","title"));
    GtkWidget *subtitle=label("Monitor de recursos Linux • NASM x86-64 + C / GTK 4","muted"); gtk_widget_set_valign(subtitle,GTK_ALIGN_END);gtk_box_append(GTK_BOX(header),subtitle);gtk_box_append(GTK_BOX(root),header);
    GtkWidget *grid=gtk_grid_new();gtk_grid_set_row_spacing(GTK_GRID(grid),12);gtk_grid_set_column_spacing(GTK_GRID(grid),12);gtk_widget_set_hexpand(grid,TRUE);
    GtkWidget *c1=card("CPU",&a->cpu_value,&a->cpu_detail);GtkWidget *c2=card("MEMÓRIA RAM",&a->mem_value,&a->mem_detail);GtkWidget *c3=card("SWAP",&a->swap_value,&a->swap_detail);
    gtk_grid_attach(GTK_GRID(grid),c1,0,0,1,1);gtk_grid_attach(GTK_GRID(grid),c2,1,0,1,1);gtk_grid_attach(GTK_GRID(grid),c3,2,0,1,1);gtk_box_append(GTK_BOX(root),grid);
    GtkWidget *meta=gtk_box_new(GTK_ORIENTATION_VERTICAL,4);gtk_widget_add_css_class(meta,"card");gtk_box_append(GTK_BOX(meta),label("SISTEMA","section"));a->uptime_value=label("Uptime: —",NULL);a->host_value=label("Host: —","muted");a->temperature_value=label("Temperatura: —","muted");gtk_box_append(GTK_BOX(meta),a->uptime_value);gtk_box_append(GTK_BOX(meta),a->host_value);gtk_box_append(GTK_BOX(meta),a->temperature_value);gtk_box_append(GTK_BOX(root),meta);
    GtkWidget *charts=gtk_grid_new();gtk_grid_set_column_spacing(GTK_GRID(charts),12);gtk_widget_set_hexpand(charts,TRUE);
    gtk_grid_attach(GTK_GRID(charts),chart_card("CPU — histórico recente",&a->cpu_chart,a,TRUE),0,0,1,1);
    gtk_grid_attach(GTK_GRID(charts),chart_card("RAM — histórico recente",&a->memory_chart,a,FALSE),1,0,1,1);gtk_box_append(GTK_BOX(root),charts);
    GtkWidget *net=gtk_box_new(GTK_ORIENTATION_VERTICAL,8);gtk_widget_add_css_class(net,"card");gtk_box_append(GTK_BOX(net),label("REDE","section"));a->network_value=label("Aguardando interfaces...","muted");gtk_box_append(GTK_BOX(net),a->network_value);gtk_box_append(GTK_BOX(root),net);
    GtkWidget *proc=gtk_box_new(GTK_ORIENTATION_VERTICAL,8);gtk_widget_add_css_class(proc,"card");gtk_box_append(GTK_BOX(proc),section("PROCESSOS (até 128 entradas)"));
    GtkWidget *ph=label("PID       NOME                     ESTADO       MEMÓRIA RESIDENTE","muted");gtk_box_append(GTK_BOX(proc),ph);
    GtkWidget *ps=gtk_scrolled_window_new();gtk_widget_set_size_request(ps,-1,190);a->process_list=gtk_list_box_new();gtk_list_box_set_selection_mode(GTK_LIST_BOX(a->process_list),GTK_SELECTION_NONE);gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(ps),a->process_list);gtk_box_append(GTK_BOX(proc),ps);gtk_box_append(GTK_BOX(root),proc);
    GtkWidget *disk=gtk_box_new(GTK_ORIENTATION_VERTICAL,8);gtk_widget_add_css_class(disk,"card");gtk_box_append(GTK_BOX(disk),section("ARMAZENAMENTO"));a->storage_list=gtk_list_box_new();gtk_list_box_set_selection_mode(GTK_LIST_BOX(a->storage_list),GTK_SELECTION_NONE);gtk_box_append(GTK_BOX(disk),a->storage_list);gtk_box_append(GTK_BOX(root),disk);
    gtk_window_present(GTK_WINDOW(a->window)); update_ui(a); g_timeout_add(1000,update_ui,a);
}
int main(int argc,char **argv) {
    AppState state={0}; GtkApplication *app=gtk_application_new("br.edu.sysmonitor.app",G_APPLICATION_DEFAULT_FLAGS);
    g_signal_connect(app,"activate",G_CALLBACK(activate),&state);
    int status=g_application_run(G_APPLICATION(app),argc,argv);g_object_unref(app);return status;
}
