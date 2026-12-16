/* Rocola de Marck-Studios: música original generada en el momento.
   No usa canciones grabadas, así que no hay archivos ni derechos de terceros. */

const GENEROS = {
  electronica: {
    bpm: 124, tono: 45, escala: [0, 3, 5, 7, 10],
    vueltas: [[[0, "m"], [-4, "M"], [3, "M"], [-2, "M"]], [[0, "m"], [3, "M"], [-2, "M"], [5, "m"]]],
  },
  rock: {
    bpm: 134, tono: 40, escala: [0, 3, 5, 7, 10],
    vueltas: [[[0, "5"], [8, "5"], [3, "5"], [10, "5"]], [[0, "5"], [3, "5"], [5, "5"], [0, "5"]]],
  },
  pop: {
    bpm: 104, tono: 48, escala: [0, 2, 4, 7, 9],
    vueltas: [[[0, "M"], [-5, "M"], [-3, "m"], [-7, "M"]], [[-3, "m"], [-7, "M"], [0, "M"], [-5, "M"]]],
  },
};
const ACORDES = { M: [0, 4, 7], m: [0, 3, 7], 5: [0, 7, 12] };
const azar = lista => lista[Math.floor(Math.random() * lista.length)];
const hz = midi => 440 * 2 ** ((midi - 69) / 12);

/* Programa las notas sobre cualquier contexto de audio. */
function crearMotor(ctx, salida, alCambiar = () => {}) {
  const ruido = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
  const datos = ruido.getChannelData(0);
  for (let n = 0; n < datos.length; n++) datos[n] = Math.random() * 2 - 1;

  const ganancia = (valor, destino) => {
    const g = ctx.createGain();
    g.gain.value = valor;
    g.connect(destino);
    return g;
  };
  const filtro = (type, frecuencia, destino, Q = .7) => {
    const f = ctx.createBiquadFilter();
    f.type = type;
    f.frequency.value = frecuencia;
    f.Q.value = Q;
    f.connect(destino);
    return f;
  };

  const limite = ctx.createDynamicsCompressor();
  limite.threshold.value = -14;
  limite.ratio.value = 5;
  limite.connect(salida);

  // El bombo "empuja" a los sintetizadores, como en la música electrónica.
  const bombeo = ganancia(1, limite);
  const retardo = ctx.createDelay(1);
  retardo.connect(ganancia(.32, retardo));
  retardo.connect(filtro("lowpass", 2600, ganancia(.4, bombeo)));
  const melodia = ganancia(1, bombeo);
  melodia.connect(retardo);

  // Guitarra: distorsión y un filtro que imita la bocina del amplificador.
  const amplificador = ctx.createWaveShaper();
  amplificador.curve = Float32Array.from({ length: 1024 }, (_, n) => Math.tanh((n / 511.5 - 1) * 7));
  amplificador.oversample = "2x";
  amplificador.connect(filtro("highpass", 110, filtro("lowpass", 3100, ganancia(.15, limite))));
  const guitarra = ganancia(.5, amplificador);

  function sinte(t, midi, dura, nivel, { onda = "sawtooth", corte = 2400, brillo = corte, destino = bombeo, ataque = .008, desafina = 0 } = {}) {
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(nivel, t + ataque);
    g.gain.setValueAtTime(nivel, t + Math.max(ataque, dura * .55));
    g.gain.linearRampToValueAtTime(0, t + dura);
    g.connect(destino);
    const f = filtro("lowpass", corte, g, 1.5);
    f.frequency.setValueAtTime(brillo, t);
    f.frequency.exponentialRampToValueAtTime(corte, t + dura);
    for (const cents of desafina ? [-desafina, desafina] : [0]) {
      const o = ctx.createOscillator();
      o.type = onda;
      o.frequency.value = hz(midi);
      o.detune.value = cents;
      o.connect(f);
      o.start(t);
      o.stop(t + dura + .02);
    }
  }

  function golpe(t, dura, nivel, tipo, frecuencia) {
    const s = ctx.createBufferSource();
    const g = ctx.createGain();
    s.buffer = ruido;
    g.gain.setValueAtTime(nivel, t);
    g.gain.exponentialRampToValueAtTime(.0001, t + dura);
    g.connect(limite);
    s.connect(filtro(tipo, frecuencia, g));
    s.start(t, Math.random() * .2);
    s.stop(t + dura);
  }

  function tono(t, desde, hasta, dura, nivel) {
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.frequency.setValueAtTime(desde, t);
    o.frequency.exponentialRampToValueAtTime(hasta, t + dura * .4);
    g.gain.setValueAtTime(nivel, t);
    g.gain.exponentialRampToValueAtTime(.0001, t + dura);
    o.connect(g).connect(limite);
    o.start(t);
    o.stop(t + dura);
  }

  const bombo = t => {
    tono(t, 150, 48, .32, .6);
    bombeo.gain.setValueAtTime(genero === "electronica" ? .4 : .8, t);
    bombeo.gain.linearRampToValueAtTime(1, t + .24);
  };
  const caja = t => { tono(t, 230, 160, .14, .22); golpe(t, .17, .3, "highpass", 1500); };
  const palmas = t => [0, .012, .025].forEach(d => golpe(t + d, .13, .16, "bandpass", 1700));
  const plato = (t, abierto) => golpe(t, abierto ? .2 : .045, abierto ? .085 : .07, "highpass", 8000);
  const platillo = t => golpe(t, .95, .14, "highpass", 5000);

  let genero, variada, vuelta, motivo, compas = 0, paso = 0, cuando = 0;

  function nuevoMotivo() {
    let grado = 5;
    motivo = Array.from({ length: 32 }, (_, n) => {
      if (Math.random() > (n % 4 === 0 ? .7 : n % 2 === 0 ? .42 : .1)) return null;
      grado = Math.max(2, Math.min(10, grado + azar([-2, -1, -1, 0, 1, 1, 2])));
      return grado;
    });
  }

  function ponerGenero(nuevo) {
    genero = nuevo;
    vuelta = azar(GENEROS[genero].vueltas);
    retardo.delayTime.value = 60 / GENEROS[genero].bpm * .75;
    compas = paso = 0;
    nuevoMotivo();
    alCambiar(genero);
  }

  const interpretes = {
    electronica(t, p, dura, raiz, notas, parte) {
      if (p % 4 === 0 && parte !== "pausa") bombo(t);
      if (p % 8 === 4 && parte !== "entrada") palmas(t);
      if (p % 4 === 2) plato(t, true);
      else if (parte === "plena") plato(t);
      if (p % 4 !== 0 && parte !== "pausa") sinte(t, raiz - 12, dura * .9, .17, { corte: 260, brillo: 900 });
      if (p === 0) notas.forEach(n => sinte(t, n + 12, dura * 16, .035, { corte: 900, ataque: .15, desafina: 9 }));
      if (parte !== "entrada") sinte(t, notas[p % 3] + (p % 8 > 4 ? 36 : 24), dura * .8, .035, { onda: "square", corte: 700, brillo: 2600, destino: melodia });
    },
    rock(t, p, dura, raiz, notas, parte) {
      const suave = parte === "pausa";
      if ([0, 6, 8].includes(p) || (p === 11 && compas % 2)) bombo(t);
      if (p % 8 === 4) caja(t);
      if (compas % 4 === 3 && p > 12 && !suave) caja(t);
      if (p % 2 === 0) plato(t, parte === "plena" && p % 4 === 0);
      if (p % 2 === 0) sinte(t, raiz, dura * 1.8, .17, { corte: 420, brillo: 800, destino: limite });
      const ataca = suave ? p === 0 : [0, 3, 6, 8, 10, 12, 14].includes(p);
      if (ataca) notas.forEach(n => sinte(t, n + 12, dura * (suave ? 15 : p === 0 ? 2.8 : 1.7), .22, { corte: 3000, destino: guitarra, desafina: 6 }));
    },
    pop(t, p, dura, raiz, notas, parte) {
      if ([0, 7, 10].includes(p) && parte !== "pausa") bombo(t);
      if (p % 8 === 4) { palmas(t); if (parte === "plena") caja(t); }
      if (p % 2 === 0 || p === 15) plato(t);
      if ([0, 3, 7, 10, 14].includes(p)) sinte(t, raiz - 12, dura * 2.4, .2, { onda: "triangle", corte: 700 });
      if ([0, 3, 6, 10, 12].includes(p)) notas.forEach(n => sinte(t, n + 12, dura * 1.9, .055, { corte: 800, brillo: 3200, desafina: 5 }));
      if (p === 0) notas.forEach(n => sinte(t, n + 24, dura * 16, .012, { corte: 1500, ataque: .25, desafina: 8 }));
    },
  };

  function tocarPaso(t) {
    const g = GENEROS[genero];
    const dura = 60 / g.bpm / 4;
    const c = compas % 16;
    const parte = c < 2 ? "entrada" : c === 10 || c === 11 ? "pausa" : c > 11 ? "plena" : "base";
    const [salto, tipo] = vuelta[compas % 4];
    const raiz = g.tono + salto;

    if (paso === 0 && (c === 2 || c === 12)) platillo(t);
    interpretes[genero](t, paso, dura, raiz, ACORDES[tipo].map(n => raiz + n), parte);

    const grado = motivo[(compas % 2) * 16 + paso];
    if (parte !== "entrada" && grado !== null) {
      const nota = g.tono + 12 + g.escala[grado % 5] + 12 * Math.floor(grado / 5);
      if (genero === "rock") sinte(t, nota + 12, dura * 2.4, .06, { corte: 2600, destino: melodia, desafina: 7 });
      else sinte(t, nota + (genero === "pop" ? 12 : 24), dura * 2.2, .075, { onda: "triangle", corte: 3000, destino: melodia });
    }

    if (++paso === 16) {
      paso = 0;
      compas++;
      if (compas % 8 === 0) nuevoMotivo();
      if (compas % 16 === 0) {
        const lista = Object.keys(GENEROS);
        if (variada) ponerGenero(lista[(lista.indexOf(genero) + 1) % lista.length]);
        else vuelta = azar(g.vueltas);
      }
    }
    return dura;
  }

  return {
    elegir(opcion, t) {
      variada = opcion === "variada";
      cuando = t;
      ponerGenero(variada ? azar(Object.keys(GENEROS)) : opcion);
    },
    programar(ahora, hasta) {
      if (cuando < ahora) cuando = ahora + .05; // la pestaña estuvo dormida
      while (cuando < hasta) cuando += tocarPaso(cuando);
    },
  };
}

/* Reproductor que usa la página. */
const rocola = {
  sonando: false,
  nivel: .5,

  iniciar(ctx, opcion, alCambiar) {
    this.detener();
    this.ctx = ctx;
    this.mezcla = ctx.createGain();
    this.mezcla.connect(ctx.destination);
    this.mezcla.gain.setValueAtTime(0, ctx.currentTime);
    this.mezcla.gain.linearRampToValueAtTime(this.nivel, ctx.currentTime + .6);
    const motor = crearMotor(ctx, this.mezcla, alCambiar);
    motor.elegir(opcion, ctx.currentTime + .1);
    // En segundo plano el navegador frena los relojes: se programa con más margen.
    const avanzar = () => motor.programar(ctx.currentTime, ctx.currentTime + (document.hidden ? 2.5 : .3));
    this.avanzar = avanzar;
    document.addEventListener("visibilitychange", avanzar);
    this.reloj = setInterval(avanzar, 80);
    avanzar();
    this.sonando = true;
  },

  detener() {
    if (!this.sonando) return;
    clearInterval(this.reloj);
    document.removeEventListener("visibilitychange", this.avanzar);
    const { mezcla, ctx } = this;
    mezcla.gain.cancelScheduledValues(ctx.currentTime);
    mezcla.gain.setTargetAtTime(0, ctx.currentTime, .08);
    setTimeout(() => mezcla.disconnect(), 600);
    this.sonando = false;
  },

  volumen(nivel) {
    this.nivel = nivel;
    if (!this.sonando) return;
    this.mezcla.gain.cancelScheduledValues(this.ctx.currentTime);
    this.mezcla.gain.setTargetAtTime(nivel, this.ctx.currentTime, .05);
  },
};
