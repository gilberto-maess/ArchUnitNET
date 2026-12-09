using Tickets.Aplicacao.Tickets.Services;
using Tickets.Aplicacao.Notifications.Services;
using Tickets.Infra;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddControllers();
builder.Services.AddSingleton<TicketRepository>();
builder.Services.AddSingleton<NotificationService>();
builder.Services.AddTransient<TicketHandler>();
builder.Services.AddTransient<TicketCounter>();
var app = builder.Build();
app.MapControllers();
app.Run();
