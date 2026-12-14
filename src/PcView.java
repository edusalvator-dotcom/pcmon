import android.media.MediaCodec;
import android.media.MediaFormat;
import android.view.Surface;
import android.view.SurfaceControl;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.lang.reflect.Method;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.ByteBuffer;

// Corre en el celular con app_process (sin APK). Recibe H.264 por un socket
// (adb forward) y lo dibuja en una capa de SurfaceFlinger encima de todo.
public class PcView {
    public static void main(String[] args) throws Exception {
        int w = Integer.parseInt(args[0]), h = Integer.parseInt(args[1]);
        int port = args.length > 2 ? Integer.parseInt(args[2]) : 27183;

        SurfaceControl sc = new SurfaceControl.Builder()
                .setName("pcview").setBufferSize(w, h).setOpaque(true).build();
        SurfaceControl.Transaction t = new SurfaceControl.Transaction();
        t.setLayer(sc, Integer.MAX_VALUE).setVisibility(sc, true);
        try { // API oculta: poner la capa en la pantalla principal (layerStack 0)
            Method m = SurfaceControl.Transaction.class.getMethod("setLayerStack", SurfaceControl.class, int.class);
            m.invoke(t, sc, 0);
        } catch (Throwable e) { System.out.println("WARN setLayerStack: " + e); }
        t.apply();
        Surface surface = new Surface(sc);
        System.out.println("SURFACE_OK " + w + "x" + h);

        ServerSocket ss = new ServerSocket(port, 1, InetAddress.getByName("127.0.0.1"));
        System.out.println("LISTENING " + port);
        System.out.flush();
        while (true) {
            Socket s = ss.accept();
            System.out.println("CONNECTED"); System.out.flush();
            try { decode(s.getInputStream(), surface, w, h); }
            catch (Throwable e) { System.out.println("STREAM_END " + e); e.printStackTrace(System.out); System.out.flush(); }
            try { s.close(); } catch (Throwable ignored) {}
        }
    }

    static void decode(InputStream in, Surface surface, int w, int h) throws Exception {
        configured = false; hasSlice = false; frames = 0;
        final MediaCodec codec = MediaCodec.createDecoderByType("video/avc");
        MediaFormat f = MediaFormat.createVideoFormat("video/avc", w, h);
        f.setInteger("low-latency", 1);
        codec.configure(f, surface, null, 0);
        codec.start();
        final boolean[] run = {true};
        Thread out = new Thread(() -> {
            MediaCodec.BufferInfo bi = new MediaCodec.BufferInfo();
            while (run[0]) {
                try {
                    int i = codec.dequeueOutputBuffer(bi, 10000);
                    if (i >= 0) { codec.releaseOutputBuffer(i, true); if (++frames == 1 || frames % 300 == 0) { System.out.println("FRAMES " + frames); System.out.flush(); } }
                } catch (Throwable e) { System.out.println("OUT_ERR " + e); System.out.flush(); return; }
            }
        });
        out.start();
        try {
            byte[] buf = new byte[1 << 16];
            ByteArrayOutputStream nal = new ByteArrayOutputStream();
            ByteArrayOutputStream au = new ByteArrayOutputStream();
            ByteArrayOutputStream cfg = new ByteArrayOutputStream();
            long[] pts = {0}; boolean[] key = {false};
            int zeros = 0; boolean started = false; int n;
            while ((n = in.read(buf)) > 0) {
                for (int k = 0; k < n; k++) {
                    int b = buf[k] & 0xff;
                    if (zeros >= 2 && b == 1) {
                        byte[] cur = nal.toByteArray();
                        int len = cur.length - 2;
                        while (len > 4 && cur[len - 1] == 0) len--;
                        if (started && len > 4) onNal(codec, cur, len, au, cfg, pts, key);
                        started = true; nal.reset();
                        nal.write(0); nal.write(0); nal.write(0); nal.write(1);
                        zeros = 0; continue;
                    }
                    zeros = (b == 0) ? zeros + 1 : 0;
                    nal.write(b);
                }
            }
        } finally {
            run[0] = false; out.join(500);
            try { codec.stop(); } catch (Throwable ignored) {}
            codec.release();
        }
    }

    static boolean configured = false, hasSlice = false;
    static int frames = 0;

    static void onNal(MediaCodec c, byte[] d, int len, ByteArrayOutputStream au,
                      ByteArrayOutputStream cfg, long[] pts, boolean[] key) {
        int type = d[4] & 0x1f;
        if (type == 9) { flush(c, au, pts, key); return; }          // AUD = frame nuevo
        if (type == 7 || type == 8) { flush(c, au, pts, key); cfg.write(d, 0, len); return; }
        if (cfg.size() > 0) {
            if (!configured) { put(c, cfg.toByteArray(), cfg.size(), 0, MediaCodec.BUFFER_FLAG_CODEC_CONFIG); configured = true; }
            else au.write(cfg.toByteArray(), 0, cfg.size());
            cfg.reset();
        }
        boolean slice = (type == 1 || type == 5);
        if (slice && hasSlice && len > 5 && (d[5] & 0x80) != 0) flush(c, au, pts, key); // frame nuevo sin AUD
        if (type == 5) key[0] = true;
        if (slice) hasSlice = true;
        au.write(d, 0, len);
    }

    static void flush(MediaCodec c, ByteArrayOutputStream au, long[] pts, boolean[] key) {
        if (au.size() == 0 || !hasSlice) return;
        hasSlice = false;
        pts[0]++;
        put(c, au.toByteArray(), au.size(), pts[0] * 16666, key[0] ? MediaCodec.BUFFER_FLAG_KEY_FRAME : 0);
        au.reset(); key[0] = false;
    }

    static void put(MediaCodec codec, byte[] data, int len, long pts, int flags) {
        int i;
        while ((i = codec.dequeueInputBuffer(10000)) < 0) { }
        ByteBuffer bb = codec.getInputBuffer(i);
        bb.clear(); int m = Math.min(len, bb.capacity()); bb.put(data, 0, m);
        codec.queueInputBuffer(i, 0, m, pts, flags);
    }
}
