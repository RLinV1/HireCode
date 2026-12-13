const {createTicket}=require('./dist/routes/tickets');
createTicket({requestId:'diagnostic',body:{text:'SYNTHETIC_PRIVATE_MARKER'}}, console.log);
